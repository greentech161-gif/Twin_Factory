from django.test import TestCase
from django.urls import reverse

from home.alerts_views import user_alerts
from home.models import Alert
from home.testing import FactoryFixtureMixin


class AlertsByRoleTests(FactoryFixtureMixin, TestCase):
    def test_each_role_sees_only_its_alerts(self):
        self.assertEqual(user_alerts(self.manager_a).count(), 1)   # مدير مصنع A
        self.assertEqual(user_alerts(self.worker_a).count(), 1)    # عامل مصنع A
        self.assertEqual(user_alerts(self.worker_b).count(), 0)    # عامل مصنع B
        self.assertEqual(user_alerts(self.platform_owner).count(), 1)
        self.assertEqual(user_alerts(self.superuser).count(), 1)

    def test_newest_alert_first(self):
        Alert.objects.create(alert_type="system", severity="low", source=self.eq_a, message="newer")
        self.assertEqual(user_alerts(self.manager_a).first().message, "newer")
        self.client.force_login(self.manager_a)
        r = self.client.get(reverse("home:alerts_api"))
        self.assertEqual(r.json()["alerts"][0]["message"], "newer")

    def test_deleted_alert_is_hidden_from_list_and_count(self):
        self.client.force_login(self.manager_a)
        r = self.client.post(reverse("home:alert_delete", args=[self.alert_a.pk]))
        self.assertEqual(r.json(), {"ok": True, "unread_count": 0})
        self.assertEqual(user_alerts(self.manager_a).count(), 0)

    def test_mark_all_read(self):
        self.client.force_login(self.manager_a)
        r = self.client.post(reverse("home:alert_mark_all_read"))
        self.assertEqual(r.json()["unread_count"], 0)
        self.alert_a.refresh_from_db()
        self.assertTrue(self.alert_a.is_read)

    def test_cannot_mark_or_delete_alert_of_another_factory(self):
        self.client.force_login(self.worker_b)
        r = self.client.post(reverse("home:alert_mark_read", args=[self.alert_a.pk]))
        self.assertEqual(r.status_code, 404)
        r = self.client.post(reverse("home:alert_delete", args=[self.alert_a.pk]))
        self.assertEqual(r.status_code, 404)
        self.alert_a.refresh_from_db()
        self.assertFalse(self.alert_a.is_read)
        self.assertFalse(self.alert_a.is_hidden)

    def test_manager_can_mark_alert_read(self):
        self.client.force_login(self.manager_a)
        r = self.client.post(reverse("home:alert_mark_read", args=[self.alert_a.pk]))
        self.assertEqual(r.status_code, 200)
        self.alert_a.refresh_from_db()
        self.assertTrue(self.alert_a.is_read)

    def test_alerts_endpoints_require_login(self):
        for name in ("home:alerts", "home:alerts_api", "home:alerts_count_api"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 302, name)

    def test_write_endpoints_reject_get(self):
        self.client.force_login(self.manager_a)
        r = self.client.get(reverse("home:alert_mark_read", args=[self.alert_a.pk]))
        self.assertEqual(r.status_code, 405)


class HeaderBadgeTests(FactoryFixtureMixin, TestCase):
    def test_alerts_count_available_on_every_page(self):
        self.client.force_login(self.manager_a)
        for name in ("home:realtime_data", "accounts:profile", "home:alerts"):
            r = self.client.get(reverse(name))
            self.assertEqual(r.status_code, 200, name)
            self.assertEqual(r.context["alerts_count"], 1, name)

    def test_count_api_matches_badge(self):
        self.client.force_login(self.manager_a)
        self.assertEqual(self.client.get(reverse("home:alerts_count_api")).json(), {"unread_count": 1})


class AdminPageTests(FactoryFixtureMixin, TestCase):
    def test_platform_owner_can_open_admin_page(self):
        self.client.force_login(self.platform_owner)
        r = self.client.get(reverse("home:super_admin"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.context["total_factories"], 2)
        self.assertEqual(len(r.context["factories"]), 2)

    def test_others_get_403_and_anonymous_redirected(self):
        self.assertEqual(self.client.get(reverse("home:super_admin")).status_code, 302)
        self.client.force_login(self.worker_a)
        self.assertEqual(self.client.get(reverse("home:super_admin")).status_code, 403)

    def test_admin_cannot_suspend_self_but_can_suspend_others(self):
        self.client.force_login(self.superuser)
        self.client.post(reverse("home:toggle_user_active", args=[self.superuser.pk]))
        self.superuser.refresh_from_db()
        self.assertTrue(self.superuser.is_active)
        self.client.post(reverse("home:toggle_user_active", args=[self.worker_a.pk]))
        self.worker_a.refresh_from_db()
        self.assertFalse(self.worker_a.is_active)


class AuditPageTests(FactoryFixtureMixin, TestCase):
    def test_only_superuser_can_open_audit(self):
        url = reverse("audit:log")
        self.assertEqual(self.client.get(url).status_code, 302)      # غير مسجل
        for user in (self.worker_a, self.manager_a, self.platform_owner):
            self.client.force_login(user)
            self.assertEqual(self.client.get(url).status_code, 403, user.username)
        self.client.force_login(self.superuser)
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_audit_filters_and_search(self):
        from audit.models import AuditLog
        AuditLog.objects.create(action="عملية يدوية", user_name="x", source="manual")
        self.client.force_login(self.superuser)
        r = self.client.get(reverse("audit:log"), {"source": "manual", "q": "يدوية"})
        self.assertContains(r, "عملية يدوية")
        r = self.client.get(reverse("audit:log"), {"source": "auto", "q": "يدوية"})
        self.assertNotContains(r, "عملية يدوية")

    def test_new_alert_is_logged_automatically(self):
        from audit.models import AuditLog
        self.assertTrue(AuditLog.objects.filter(source="auto", action__contains="تنبيه جديد").exists())
