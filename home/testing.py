"""أدوات الاختبارات: مصنعان (A و B) ومستخدمون بأدوار مختلفة."""
from django.contrib.auth.models import User

from accounts.models import Profile
from home.models import Alert, Equipment, Factory, ProductionLine


def make_user(username, role, factory=None, superuser=False):
    user = User.objects.create_user(username, password="x", is_superuser=superuser)
    profile, _ = Profile.objects.get_or_create(user=user)
    profile.role = role
    profile.factory = factory
    profile.save()
    return user


class FactoryFixtureMixin:
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user("owner", password="x")
        cls.factory_a = Factory.objects.create(name="A", user=cls.owner)
        cls.factory_b = Factory.objects.create(name="B", user=cls.owner)
        line_a = ProductionLine.objects.create(name="LA", factory=cls.factory_a)
        line_b = ProductionLine.objects.create(name="LB", factory=cls.factory_b)
        cls.eq_a = Equipment.objects.create(name="EA", production_line=line_a)
        cls.eq_b = Equipment.objects.create(name="EB", production_line=line_b)
        cls.alert_a = Alert.objects.create(
            alert_type="system", severity="high", source=cls.eq_a, message="alert A"
        )
        cls.manager_a = make_user("manager_a", "factory_manager", cls.factory_a)
        cls.worker_a = make_user("worker_a", "worker", cls.factory_a)
        cls.worker_b = make_user("worker_b", "worker", cls.factory_b)
        cls.platform_owner = make_user("pown", "platform_owner")
        cls.superuser = make_user("sup", "platform_owner", superuser=True)
