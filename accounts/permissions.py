from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

from .models import Profile


def get_user_role(user) -> str:
    """إرجاع الدور الفعلي للمستخدم: platform_owner | factory_manager | worker."""
    if not user or not user.is_authenticated:
        return ""
    if user.is_superuser:
        return Profile.Role.PLATFORM_OWNER
    profile = getattr(user, "profile", None)
    if not profile:
        return Profile.Role.WORKER
    if profile.role == Profile.Role.PLATFORM_OWNER:
        return Profile.Role.PLATFORM_OWNER
    if profile.role == Profile.Role.FACTORY_MANAGER:
        return Profile.Role.FACTORY_MANAGER
    return Profile.Role.WORKER


def is_platform_owner(user) -> bool:
    return get_user_role(user) == Profile.Role.PLATFORM_OWNER


def is_factory_manager(user) -> bool:
    return get_user_role(user) == Profile.Role.FACTORY_MANAGER


def is_factory_worker(user) -> bool:
    return get_user_role(user) == Profile.Role.WORKER


def can_add_factory_assets(user) -> bool:
    """إضافة خط إنتاج أو معدة: لمدير المصنع والمسؤول الشامل فقط."""
    return get_user_role(user) in (
        Profile.Role.FACTORY_MANAGER,
        Profile.Role.PLATFORM_OWNER,
    )


def can_submit_complaint(user) -> bool:
    """رفع شكوى: لعامل المصنع ومدير المصنع فقط (مالك المنصة يراجع الشكاوى ولا يرفعها)."""
    return get_user_role(user) in (
        Profile.Role.WORKER,
        Profile.Role.FACTORY_MANAGER,
    )


def can_manage_complaints(user) -> bool:
    """إدارة ومراجعة الشكاوي: لمدير المصنع والمسؤول الشامل."""
    return get_user_role(user) in (
        Profile.Role.FACTORY_MANAGER,
        Profile.Role.PLATFORM_OWNER,
    )


def role_required(*allowed_roles):
    """مُزخرف للتحقق من أن دور المستخدم ضمن الأدوار المسموحة."""
    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            current_role = get_user_role(request.user)
            if current_role not in allowed_roles:
                raise PermissionDenied("ليس لديك صلاحية للوصول إلى هذه الصفحة.")
            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator


platform_owner_required = role_required(Profile.Role.PLATFORM_OWNER)
manager_or_owner_required = role_required(
    Profile.Role.FACTORY_MANAGER,
    Profile.Role.PLATFORM_OWNER,
)
complaint_submitter_required = role_required(
    Profile.Role.WORKER,
    Profile.Role.FACTORY_MANAGER,
)