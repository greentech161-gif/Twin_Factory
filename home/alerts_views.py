from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_GET, require_POST
from accounts.permissions import is_platform_owner
from audit.services import log_action
from .access import accessible_factories
from django.db.models import Q
from .models import Alert


def user_alerts(user):
    """تنبيهات المستخدم حسب دوره، الأحدث أولاً (بدون المخفي): مالك المنصة يرى الكل، وغيره مصنعه فقط."""
    qs = Alert.objects.filter(is_hidden=False).order_by("-created_at")
    if is_platform_owner(user):
        return qs
    factories = accessible_factories(user)
    return qs.filter(
        Q(source__factory__in=factories) | Q(source__production_line__factory__in=factories)
    ).distinct()


def unread_count(user):
    return user_alerts(user).filter(is_read=False).count()


def _serialize(alert):
    return {
        "id": alert.id,
        "type": alert.alert_type,
        "type_label": alert.get_alert_type_display(),
        "severity": alert.severity,
        "severity_label": alert.get_severity_display(),
        "message": alert.message,
        "equipment": alert.source.name,
        "created_at": alert.created_at.isoformat(),
        "is_read": alert.is_read,
        "is_resolved": alert.is_resolved,
    }


@login_required
def alerts_page(request):
    alerts = user_alerts(request.user).select_related("source")
    context = {
        "alerts": alerts,
        "unread_count": unread_count(request.user),
        "severity_choices": Alert.SEVERITY_CHOICES,
    }
    return render(request, "home/alerts.html", context)


@login_required
@require_GET
def alerts_api(request):
    qs = user_alerts(request.user).select_related("source")
    severity = request.GET.get("severity")
    if severity:
        qs = qs.filter(severity=severity)
    if request.GET.get("unread") == "1":
        qs = qs.filter(is_read=False)
    return JsonResponse({
        "alerts": [_serialize(a) for a in qs],
        "count": qs.count(),
        "unread_count": unread_count(request.user),
    })


@login_required
@require_GET
def alerts_count_api(request):
    return JsonResponse({"unread_count": unread_count(request.user)})


@login_required
@require_POST
def alert_mark_read(request, pk):
    alert = get_object_or_404(user_alerts(request.user), pk=pk)
    alert.is_read = True
    alert.save(update_fields=["is_read"])
    log_action(f"تعليم تنبيه كمقروء (#{alert.id}): {alert.message[:60]}", user=request.user)
    return JsonResponse({"ok": True, "unread_count": unread_count(request.user)})


@login_required
@require_POST
def alert_mark_all_read(request):
    count = user_alerts(request.user).filter(is_read=False).update(is_read=True)
    if count:
        log_action(f"تعليم {count} تنبيه كمقروء", user=request.user)
    return JsonResponse({"ok": True, "unread_count": 0})


@login_required
@require_POST
def alert_delete(request, pk):
    alert = get_object_or_404(user_alerts(request.user), pk=pk)
    alert.is_hidden = True
    alert.save(update_fields=["is_hidden"])
    log_action(f"حذف تنبيه (#{alert.id}): {alert.message[:60]}", user=request.user)
    return JsonResponse({"ok": True, "unread_count": unread_count(request.user)})