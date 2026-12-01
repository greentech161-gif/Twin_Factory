from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.permissions import is_platform_owner
from audit.services import log_action

from .models import Alert, Equipment, Factory


def super_admin_required(view):
    """يسمح فقط للمسؤول عن كل المصانع / مالك التطبيق. غيره يحصل على 403."""
    @login_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not is_platform_owner(request.user):
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapper


@super_admin_required
def super_admin(request):
    # ---- المستخدمين (مع فلتر الحالة: all / active / suspended) ----
    status = request.GET.get("status", "all")
    users_qs = User.objects.prefetch_related("factories", "profile").order_by("-date_joined")
    if status == "active":
        users_qs = users_qs.filter(is_active=True)
    elif status == "suspended":
        users_qs = users_qs.filter(is_active=False)

    users = []
    for u in users_qs:
        profile = getattr(u, "profile", None)
        users.append({
            "id": u.id,
            "name": u.get_full_name() or u.username,
            "email": u.email,
            "role": profile.get_role_display() if profile else ("مالك التطبيق" if u.is_superuser else "عامل المصنع"),
            "factories": "، ".join(f.name for f in u.factories.all()) or "لم ينشأ بعد",
            "date_joined": u.date_joined,
            "last_login": u.last_login,
            "is_active": u.is_active,
            "is_self": u.id == request.user.id,
        })

    # ---- المصانع -> الخطوط -> المعدات -> التنبيهات النشطة ----
    factories = []
    factories_qs = Factory.objects.select_related("user").prefetch_related(
        "lines__equipments__alerts",
        "equipments__alerts",
    )

    def _prepare_equipment_card_data(eq):
        active = [a for a in eq.alerts.all() if not a.is_resolved and not a.is_hidden]
        critical_cnt = sum(1 for a in active if a.severity == "critical")
        high_critical_cnt = sum(1 for a in active if a.severity in ("high", "critical"))
        readings = eq.last_readings or {}
        return {
            "item": {
                "name": eq.name,
                "code": eq.code,
                "active_alerts": active,
                "temperature": readings.get("temperature"),
                "humidity": readings.get("humidity"),
                "pressure": readings.get("pressure"),
                "last_reading_at": eq.last_reading_at,
            },
            "critical": critical_cnt,
            "high_critical": high_critical_cnt,
        }
    
    for f in factories_qs:
        lines = []
        equipment_count = 0
        critical = 0
        high_critical_alerts_count = 0

        for line in f.lines.all():
            equipments = []
            for eq in line.equipments.all():
                equipment_count += 1
                res = _prepare_equipment_card_data(eq)
                critical += res["critical"]
                high_critical_alerts_count += res["high_critical"]
                equipments.append(res["item"])
            lines.append({"name": line.name, "equipments": equipments})

        unassigned_equipments = []
        for eq in f.equipments.all():
            if eq.production_line_id is None:
                equipment_count += 1
                res = _prepare_equipment_card_data(eq)
                critical += res["critical"]
                high_critical_alerts_count += res["high_critical"]
                unassigned_equipments.append(res["item"])

        if unassigned_equipments:
            lines.append({"name": "بدون خط إنتاج", "equipments": unassigned_equipments})

        is_unstable = high_critical_alerts_count > 0
        factories.append({
            "id": f.id,
            "name": f.name,
            "location": f.location,
            "owner": f.user,
            "lines": lines,
            "lines_count": f.lines.count(),
            "equipment_count": equipment_count,
            "critical_alerts": critical,
            "high_critical_alerts_count": high_critical_alerts_count,
            "is_unstable": is_unstable,
            "factory_status_text": (
                f"غير مستقر · توجد تنبيهات ({high_critical_alerts_count})"
                if is_unstable
                else "مستقر"
            ),
        })

    context = {
        "total_users": User.objects.count(),
        "total_factories": Factory.objects.count(),
        "total_equipment": Equipment.objects.count(),
        "critical_alerts": Alert.objects.filter(
            severity="critical", is_resolved=False
        ).count(),
        "users": users,
        "factories": factories,
        "status": status,
    }
    return render(request, "home/super_admin.html", context)


@super_admin_required
@require_POST
def toggle_user_active(request, pk):
    """إيقاف مؤقت / تفعيل مستخدم."""
    user = get_object_or_404(User, pk=pk)
    if user.pk == request.user.pk:
        messages.error(request, "لا يمكنك إيقاف حسابك الخاص.")
        return redirect("home:super_admin")

    user.is_active = not user.is_active
    user.save(update_fields=["is_active"])
    log_action(
        f"{'تفعيل' if user.is_active else 'إيقاف'} المستخدم {user.username}",
        user=request.user,
    )
    messages.success(
        request,
        "تم تفعيل المستخدم." if user.is_active else "تم إيقاف المستخدم مؤقتًا.",
    )
    return redirect("home:super_admin")