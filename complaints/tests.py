from django.test import TestCase
from django.urls import reverse

from complaints.forms import ComplaintForm
from complaints.models import Complaint
from home.testing import FactoryFixtureMixin


class ComplaintFormTests(FactoryFixtureMixin, TestCase):
    def test_worker_sees_equipment_of_assigned_factory(self):
        qs = ComplaintForm(user=self.worker_a).fields["equipment"].queryset
        self.assertEqual([e.name for e in qs], ["EA"])

    def test_worker_cannot_submit_for_other_factory_equipment(self):
        form = ComplaintForm(
            {"equipment": self.eq_b.pk, "title": "t", "description": "d", "priority": "medium"},
            user=self.worker_a,
        )
        self.assertFalse(form.is_valid())

    def test_all_fields_are_required_except_image(self):
        form = ComplaintForm({}, user=self.worker_a)
        self.assertFalse(form.is_valid())
        self.assertEqual(set(form.errors), {"equipment", "title", "description", "priority"})

    def test_worker_submits_complaint(self):
        self.client.force_login(self.worker_a)
        r = self.client.post(reverse("complaints:submit"), {
            "equipment": self.eq_a.pk, "title": "عطل", "description": "وصف", "priority": "high",
        })
        self.assertRedirects(r, reverse("complaints:my_complaints"))
        c = Complaint.objects.get(title="عطل")
        self.assertEqual((c.user, c.status, c.priority), (self.worker_a, "new", "high"))

    def test_manager_cannot_submit_complaint(self):
        self.client.force_login(self.manager_a)
        self.assertEqual(self.client.get(reverse("complaints:submit")).status_code, 403)


class WorkerComplaintsTests(FactoryFixtureMixin, TestCase):
    def test_worker_sees_only_own_complaints_and_statuses(self):
        for status, label in (("new", "جديدة"), ("in_progress", "قيد المعالجة"), ("done", "تمت")):
            Complaint.objects.create(user=self.worker_a, equipment=self.eq_a, title=f"mine-{status}",
                                     description="d", status=status)
        Complaint.objects.create(user=self.worker_b, equipment=self.eq_b, title="theirs", description="d")
        self.client.force_login(self.worker_a)
        r = self.client.get(reverse("complaints:my_complaints"))
        self.assertContains(r, "mine-new")
        self.assertNotContains(r, "theirs")
        for label in ("جديدة", "قيد المعالجة", "تمت"):
            self.assertContains(r, label)
        self.assertEqual(r.context["counts"]["total"], 3)

    def test_status_filter(self):
        Complaint.objects.create(user=self.worker_a, equipment=self.eq_a, title="n", description="d")
        Complaint.objects.create(user=self.worker_a, equipment=self.eq_a, title="d1", description="d", status="done")
        self.client.force_login(self.worker_a)
        r = self.client.get(reverse("complaints:my_complaints"), {"status": "done"})
        self.assertEqual([c.title for c in r.context["complaints"]], ["d1"])

    def test_all_tab_is_highlighted_by_default(self):
        self.client.force_login(self.worker_a)
        for params in ({}, {"status": "bogus"}):
            r = self.client.get(reverse("complaints:my_complaints"), params)
            html = r.content.decode()
            self.assertEqual(html.count("cp-tab is-active"), 1, params)
            self.assertLess(html.index("cp-tab is-active"), html.index("?status=new"), params)

    def test_worker_cannot_open_someone_elses_complaint(self):
        other = Complaint.objects.create(user=self.worker_b, equipment=self.eq_b, title="t", description="d")
        self.client.force_login(self.worker_a)
        self.assertEqual(self.client.get(reverse("complaints:detail", args=[other.pk])).status_code, 404)

    def test_worker_cannot_open_manager_pages(self):
        self.client.force_login(self.worker_a)
        self.assertEqual(self.client.get(reverse("complaints:manager_list")).status_code, 403)


class OwnerComplaintsPermissionTests(TestCase):
    """مالك المنصة يراجع بلاغات كل الشركات ولا يرفع بلاغات."""

    def setUp(self):
        from django.contrib.auth import get_user_model

        self.owner = get_user_model().objects.create_superuser(
            "owner_t", "owner_t@example.com", "pass12345!x"
        )
        self.client.force_login(self.owner)

    def test_owner_cannot_submit_complaint(self):
        self.assertEqual(self.client.get(reverse("complaints:submit")).status_code, 403)

    def test_owner_can_open_manager_list(self):
        self.assertEqual(self.client.get(reverse("complaints:manager_list")).status_code, 200)

    def test_owner_header_has_no_submit_links(self):
        r = self.client.get(reverse("complaints:manager_list"))
        self.assertNotContains(r, 'href="%s"' % reverse("complaints:submit"))
        self.assertNotContains(r, 'href="%s"' % reverse("complaints:my_complaints"))


class ManagerComplaintsIsolationTests(TestCase):
    """مدير المصنع ما يشوف بلاغات مصنع ثاني (حتى لو ما عنده بلاغات)."""

    def setUp(self):
        from django.contrib.auth import get_user_model

        from accounts.models import Profile

        user_model = get_user_model()
        self.worker = user_model.objects.create_user("iso_worker", password="pass12345!x")
        self.manager = user_model.objects.create_user("iso_manager", password="pass12345!x")
        Profile.objects.update_or_create(
            user=self.manager, defaults={"role": Profile.Role.FACTORY_MANAGER}
        )
        self.other = Complaint.objects.create(
            user=self.worker, title="other-factory", description="d"
        )
        self.client.force_login(self.manager)

    def test_manager_without_factory_sees_no_complaints(self):
        r = self.client.get(reverse("complaints:manager_list"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(list(r.context["complaints"]), [])

    def test_manager_cannot_open_other_factory_complaint(self):
        r = self.client.get(reverse("complaints:manager_detail", args=[self.other.pk]))
        self.assertEqual(r.status_code, 404)
