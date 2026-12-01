from .alerts_views import unread_count


def alerts_count_context(request):
    """عدد التنبيهات غير المقروءة للهيدر في كل الصفحات."""
    user = getattr(request, "user", None)
    if user and user.is_authenticated:
        return {"alerts_count": unread_count(user)}
    return {"alerts_count": 0}
