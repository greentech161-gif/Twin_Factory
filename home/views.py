import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import redirect, render
import hmac
from django.conf import settings
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST
from .connection import is_connected, mark_offline, mark_seen

from accounts.permissions import (
    can_add_factory_assets,
    get_user_role,
    is_platform_owner,
    manager_or_owner_required,
    platform_owner_required,
)
from .ai_service import ask_gemini_assistant
from .alerts_views import unread_count
from .models import Equipment, Factory, ProductionLine, Sensor


def _accessible_factories(user):
    if is_platform_owner(user):
        return Factory.objects.all()
    profile = getattr(user, "profile", None)
    assigned_id = getattr(profile, "factory_id", None)
    q = Q(user=user)
    if assigned_id:
        q |= Q(id=assigned_id)
    qs = Factory.objects.filter(q).distinct()
    # إذا كان عامل مصنع ولا يملك مصنعاً مرتبطاً بعد، نعرض المصانع المتاحة للعرض فقط
    if not qs.exists() and get_user_role(user) == "worker":
        return Factory.objects.all()
    return qs



def landing(request):
    if request.user.is_authenticated and is_platform_owner(request.user):
        return redirect("home:super_admin")
    return render(request, "home/landing.html")


@login_required
def dashboard(request):
    role = get_user_role(request.user)
    if is_platform_owner(request.user):
        return redirect("home:super_admin")

    if not request.user.is_superuser and Factory.objects.filter(user=request.user).count() == 0:
        return redirect("home:add_factory")

    factories = _accessible_factories(request.user)
    lines_qs = ProductionLine.objects.filter(factory__in=factories)
    equipment_qs = Equipment.objects.filter(production_line__factory__in=factories)

    context = {
        "alerts_count": unread_count(request.user),
        "user_role": role,
        "can_add_assets": can_add_factory_assets(request.user),
        "factories": factories,
        "lines": lines_qs,
        "equipments": equipment_qs,
        "devices_count": equipment_qs.count() or 14,
        "monthly_usage": "1,240",
        "equipment_count": equipment_qs.count(),
        "lines_count": lines_qs.count(),
        "last_invoice": "3,420",
    }
    return render(request, "home/dashboard.html", context)


@manager_or_owner_required
def add_line(request):
    factories = _accessible_factories(request.user)
    if request.method == "POST":
        line_name = request.POST.get("line_name")
        line_location = request.POST.get("line_location")
        factory_id = request.POST.get("factory_id")
        selected_equipment_ids = request.POST.getlist("equipment")

        if not line_name:
            messages.error(request, "اسم خط الإنتاج مطلوب.")
            return redirect("home:add_line")

        selected_factory = factories.filter(id=factory_id).first() or factories.first()
        new_line = ProductionLine.objects.create(
            name=line_name,
            location=line_location,
            factory=selected_factory,
        )

        if selected_equipment_ids:
            Equipment.objects.filter(id__in=selected_equipment_ids).update(production_line=new_line)

        messages.success(request, "تم إنشاء خط الإنتاج بنجاح.")
        return redirect("home:dashboard")

    free_equipment = Equipment.objects.filter(production_line__isnull=True)
    return render(
        request,
        "home/add_line.html",
        {
            "free_equipment": free_equipment,
            "factories": factories,
        },
    )


@manager_or_owner_required
def add_equipment(request):
    lines = ProductionLine.objects.filter(factory__in=_accessible_factories(request.user))
    if request.method == "POST":
        eq_name = request.POST.get("eq_name")
        eq_code = request.POST.get("eq_code")
        eq_type = request.POST.get("eq_type")
        eq_line_id = request.POST.get("eq_line")
        eq_location = request.POST.get("eq_location")
        eq_power = request.POST.get("eq_power")
        eq_date = request.POST.get("eq_date")
        dev_id = request.POST.get("device_id")
        dev_method = request.POST.get("device_method")
        dev_address = request.POST.get("device_address")

        if not eq_name:
            messages.error(request, "اسم المعدة مطلوب.")
            return redirect("home:add_equipment")

        production_line = lines.filter(id=eq_line_id).first() if eq_line_id else None

        new_equipment = Equipment.objects.create(
            name=eq_name,
            code=eq_code,
            equipment_type=eq_type,
            location=eq_location,
            power_kw=eq_power if eq_power else None,
            installation_date=eq_date if eq_date else None,
            production_line=production_line,
            device_id=dev_id,
            device_method=dev_method,
            device_address=dev_address if dev_method != "manual" else None,
        )

        sensor_signals = request.POST.getlist("sensor_signal")
        sensor_names = request.POST.getlist("sensor_name")
        sensor_kinds = request.POST.getlist("sensor_kind")
        sensor_units = request.POST.getlist("sensor_unit")
        sensor_models = request.POST.getlist("sensor_model")

        for i in range(len(sensor_names)):
            if sensor_names[i].strip():
                Sensor.objects.create(
                    equipment=new_equipment,
                    signal_type=sensor_signals[i],
                    name=sensor_names[i],
                    measurement_type=sensor_kinds[i],
                    unit=sensor_units[i],
                    sensor_model=sensor_models[i],
                )

        messages.success(request, "تم حفظ المعدة وحساساتها بنجاح.")
        return redirect("home:dashboard")

    return render(
        request,
        "home/add_equipment.html",
        {
            "lines": lines,
            "selected_line": request.GET.get("selected_line", ""),
        },
    )


@login_required
def equipment_list(request):
    if is_platform_owner(request.user):
        equipments = Equipment.objects.select_related("production_line", "production_line__factory").order_by("-created_at")
        production_lines = ProductionLine.objects.select_related("factory").annotate(
            equipment_count=Count("equipments")
        ).order_by("name")
    else:
        factories = _accessible_factories(request.user)
        equipments = Equipment.objects.filter(
            Q(production_line__factory__in=factories) | Q(production_line__isnull=True)
        ).select_related("production_line", "production_line__factory").order_by("-created_at")
        production_lines = ProductionLine.objects.filter(factory__in=factories).select_related("factory").annotate(
            equipment_count=Count("equipments")
        ).order_by("name")

    return render(
        request,
        "home/equipment.html",
        {
            "equipments": equipments,
            "equipment_count": equipments.count(),
            "production_lines": production_lines,
            "can_add_assets": can_add_factory_assets(request.user),
        },
    )


@login_required
def services_list(request):
    return render(request, "home/services.html")



def user_equipments(user):
    qs = Equipment.objects.select_related("production_line__factory")
    return qs if user.is_superuser else qs.filter(production_line__factory__user=user)

@login_required
def realtime_data(request):
    equipments = user_equipments(request.user).order_by("name")
    factories = (Factory.objects.all() if request.user.is_superuser
                 else Factory.objects.filter(user=request.user)).order_by("name")
    lines = ProductionLine.objects.filter(factory__in=factories).order_by("name")
    return render(request, "home/realtime_data.html", {
        "equipments": equipments,
        "factories": factories,
        "lines": lines,
    })

@login_required
@require_GET
def realtime_status_api(request):
    eq = get_object_or_404(user_equipments(request.user), pk=request.GET.get("equipment"))
    connected = is_connected(eq)
    if not connected and eq.is_online:   # يكتشف الانقطاع حتى لو الفحص الدوري متوقف
        mark_offline(eq)
    seconds = int((timezone.now() - eq.last_seen).total_seconds()) if eq.last_seen else None
    return JsonResponse({
        "equipment": eq.id,
        "connected": connected,
        "never_connected": eq.last_seen is None,
        "seconds_since": seconds,
    })

@csrf_exempt
@require_POST
def ingest_readings(request):
    expected = getattr(settings, "DEVICE_API_KEY", "")
    if not expected or not hmac.compare_digest(request.headers.get("X-API-Key", ""), expected):
        return JsonResponse({"ok": False}, status=401)
    try:
        data = json.loads(request.body)
    except ValueError:
        return JsonResponse({"ok": False}, status=400)

    device_id = data.get("device_id") if isinstance(data, dict) else None
    if not device_id:
        return JsonResponse({"ok": False}, status=400)

    eq = Equipment.objects.filter(device_id=device_id).first()
    if not eq:
        return JsonResponse({"ok": False}, status=404)

    mark_seen(eq)
    return JsonResponse({"ok": True})

@login_required
def ai_assistant(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            user_message = data.get("message", "")
            ai_response_text = ask_gemini_assistant(user_message)
            return JsonResponse({"status": "success", "response": ai_response_text})
        except Exception as e:
            return JsonResponse({"status": "error", "message": str(e)}, status=500)

    return render(request, "home/ai_assistant.html")


@manager_or_owner_required
def add_factory(request):
    if request.method == "POST":
        factory_name = request.POST.get("factory_name")
        factory_location = request.POST.get("factory_location")

        if not factory_name:
            messages.error(request, "اسم المصنع مطلوب.")
            return redirect("home:add_factory")

        Factory.objects.create(
            name=factory_name,
            location=factory_location,
            user=request.user,
        )
        messages.success(request, "تم إنشاء مصنعك بنجاح! يمكنك الآن إضافة خطوط الإنتاج.")
        return redirect("home:dashboard")

    return render(request, "home/add_factory.html")


@platform_owner_required
def super_admin(request):
    return render(request, "home/super_admin.html")