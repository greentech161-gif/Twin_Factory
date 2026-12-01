from .models import AuditLog


def log_action(action, user=None, source=None):
    """
    تسجل عملية في سجل التدقيق.
    - إذا فيه مستخدم مسجل: المصدر "يدوي" افتراضيًا.
    - إذا ما فيه مستخدم (النظام): المصدر "تلقائي" افتراضيًا.
    """
    has_user = user is not None and getattr(user, "is_authenticated", False)
    if source is None:
        source = AuditLog.Source.MANUAL if has_user else AuditLog.Source.AUTO
    return AuditLog.objects.create(
        user=user if has_user else None,
        user_name=user.username if has_user else "",
        action=action,
        source=source,
    )