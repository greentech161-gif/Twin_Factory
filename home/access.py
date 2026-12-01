"""من يرى أي مصنع/معدة؟ مصدر واحد تعتمد عليه التنبيهات وصفحة الشكاوى."""
from django.db.models import Q

from accounts.permissions import is_platform_owner

from .models import Equipment, Factory


def accessible_factories(user):
    """مالك المنصة: كل المصانع. غيره: مصنعه (Factory.user) أو المصنع المربوط بملفه (Profile.factory)."""
    if not user or not user.is_authenticated:
        return Factory.objects.none()
    if is_platform_owner(user):
        return Factory.objects.all()
    q = Q(user=user)
    factory_id = getattr(getattr(user, "profile", None), "factory_id", None)
    if factory_id:
        q |= Q(id=factory_id)
    return Factory.objects.filter(q).distinct()


def accessible_equipment(user):
    if not user or not user.is_authenticated:
        return Equipment.objects.none()
    if is_platform_owner(user):
        return Equipment.objects.all()
    factories = accessible_factories(user)
    return Equipment.objects.filter(
        Q(factory__in=factories) | Q(production_line__factory__in=factories)
    ).distinct()
