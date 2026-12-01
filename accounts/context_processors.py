from .permissions import (
    can_add_factory_assets,
    can_manage_complaints,
    can_submit_complaint,
    get_user_role,
    is_platform_owner,
)


def role_permissions_context(request):
    user = getattr(request, "user", None)
    role = get_user_role(user) if user and user.is_authenticated else ""
    return {
        "user_role": role,
        "is_platform_owner": is_platform_owner(user) if user and user.is_authenticated else False,
        "can_add_assets": can_add_factory_assets(user) if user and user.is_authenticated else False,
        "can_submit_complaint": can_submit_complaint(user) if user and user.is_authenticated else False,
        "can_manage_complaints": can_manage_complaints(user) if user and user.is_authenticated else False,
    }