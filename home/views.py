import hmac
import json
from datetime import timedelta
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST
from accounts.permissions import (
    can_add_factory_assets,
    get_user_role,
    is_platform_owner,
    manager_or_owner_required,
    platform_owner_required,
)
from .ai_service import ask_gemini_assistant
from .alerts_views import unread_count
from .connection import is_connected, mark_offline
from .models import Alert, Equipment, Factory, ProductionLine, Sensor
from django.urls import reverse

def _accessible_factories(user):
    if is_platform_owner(user):
        return Factory.objects.all()
    profile = getattr(user, "profile", None)
    assigned_id = getattr(profile, "factory_id", None)
    q = Q(user=user)
    if assigned_id:
        q |= Q(id=assigned_id)
    qs = Factory.objects.filter(q).distinct()
    if not qs.exists() and get_user_role(user) == "worker":
        return Factory.objects.all()
    return qs


def _to_float(val):
    try:
        if val is None or val == "":
            return None
        return float(val)
    except (TypeError, ValueError):
        return None


def _map_alert_type(measurement_type: str) -> str:
    m = (measurement_type or "").lower()
    if "temp" in m or "حرار" in m:
        return "temperature"
    if "hum" in m or "رطوب" in m:
        return "humidity"
    if "pres" in m or "ضغط" in m:
        return "pressure"
    return "system"


def _evaluate_readings_and_create_alerts(equipment: Equipment, readings_map: dict):
    """يفحص القراءات مقابل الحدود الطبيعية للحساسات ويُنشئ تنبيهات عند تجاوز النطاق."""
    created_alerts = []
    recent_cutoff = timezone.now() - timedelta(minutes=5)

    for sensor in equipment.sensors.all():
        candidates = [
            sensor.measurement_type,
            sensor.name,
            _map_alert_type(sensor.measurement_type or sensor.name),
        ]
        val = None
        for key in candidates:
            if key and key in readings_map:
                val = _to_float(readings_map[key])
                if val is not None:
                    break

        if val is None:
            continue

        breach_reason = None
        severity = "medium"

        if sensor.max_normal is not None and val > sensor.max_normal:
            diff = val - sensor.max_normal
            ratio = diff / max(abs(sensor.max_normal), 1.0)
            severity = "critical" if ratio >= 0.25 else "high"
            unit = sensor.unit or ""
            breach_reason = (
                f"تجاوز قراءة الحساس ({sensor.name}) الحد الأعلى الطبيعي "
                f"({val} {unit} > {sensor.max_normal} {unit}) — احتمال عطل مرتفع."
            )
        elif sensor.min_normal is not None and val < sensor.min_normal:
            diff = sensor.min_normal - val
            ratio = diff / max(abs(sensor.min_normal), 1.0)
            severity = "critical" if ratio >= 0.25 else "medium"
            unit = sensor.unit or ""
            breach_reason = (
                f"انخفاض قراءة الحساس ({sensor.name}) عن الحد الأدنى الطبيعي "
                f"({val} {unit} < {sensor.min_normal} {unit}) — احتمال خلل تشغيلي."
            )

        if breach_reason:
            already_exists = Alert.objects.filter(
                source=equipment,
                message=breach_reason,
                created_at__gte=recent_cutoff,
                is_hidden=False,
            ).exists()
            if not already_exists:
                alert = Alert.objects.create(
                    alert_type=_map_alert_type(sensor.measurement_type or sensor.name),
                    severity=severity,
                    source=equipment,
                    message=breach_reason,
                )
                created_alerts.append(alert)

    return created_alerts


def _apply_equipment_readings(equipment: Equipment, readings_map: dict):
    """يحفظ القراءات على المعدة، يحدّث حالة الاتصال والوقت، ويقيّم التنبيهات."""
    clean_readings = {}
    for k, v in (readings_map or {}).items():
        num = _to_float(v)
        if num is not None:
            clean_readings[k] = num

    now = timezone.now()
    if clean_readings:
        merged = dict(equipment.last_readings or {})
        merged.update(clean_readings)
        equipment.last_readings = merged
    equipment.last_reading_at = now
    equipment.last_seen = now
    equipment.is_online = True
    equipment.save(
        update_fields=[
            "last_readings",
            "last_reading_at",
            "last_seen",
            "is_online",
            "updated_at",
        ]
    )

    return _evaluate_readings_and_create_alerts(equipment, clean_readings)


def _build_fault_prediction(equipment_qs):
    """حساب مؤشر توقع الأعطال من التنبيهات النشطة والحدود المسجلة على الحساسات."""
    active_alerts = Alert.objects.filter(
        source__in=equipment_qs,
        is_hidden=False,
        is_resolved=False,
    ).select_related("source")

    critical_cnt = active_alerts.filter(severity="critical").count()
    high_cnt = active_alerts.filter(severity="high").count()
    medium_cnt = active_alerts.filter(severity="medium").count()
    low_cnt = active_alerts.filter(severity="low").count()

    sensors_with_limits = Sensor.objects.filter(
        equipment__in=equipment_qs
    ).filter(Q(min_normal__isnull=False) | Q(max_normal__isnull=False))

    raw_score = (critical_cnt * 32) + (high_cnt * 20) + (medium_cnt * 12) + (low_cnt * 6)
    if raw_score == 0 and sensors_with_limits.exists():
        risk_percent = 14
    elif raw_score == 0:
        risk_percent = 18
    else:
        risk_percent = min(96, max(15, raw_score))

    if risk_percent >= 60:
        risk_level = "high"
        risk_label = "خطر مرتفع"
        eta_text = "خلال 24 إلى 72 ساعة"
        recommendation = "افحص الحساسات المتجاوزة للحد الطبيعي وأوقف التشغيل غير الضروري فوراً."
    elif risk_percent >= 30:
        risk_level = "medium"
        risk_label = "خطر متوسط"
        eta_text = "خلال 3 إلى 5 أيام"
        recommendation = "جدول فحصاً وقائياً للمعدة وتأكد من استقرار قراءات الحرارة والضغط والرطوبة."
    else:
        risk_level = "low"
        risk_label = "مستقر"
        eta_text = "لا يوجد عطل وشيك"
        recommendation = "القراءات ضمن النطاق الطبيعي المحدد؛ استمر في المراقبة الدورية."

    latest_alert = active_alerts.order_by("-created_at").first()
    if latest_alert:
        cause_text = latest_alert.message
    elif sensors_with_limits.exists():
        cause_text = "جميع الحساسات المربوطة ضمن الحدود الطبيعية المحددة."
    else:
        cause_text = "أضف حدوداً طبيعية للحساسات لتفعيل التنبؤ الدقيق بتجاوز القيم."

    temp_cnt = active_alerts.filter(alert_type="temperature").count()
    hum_cnt = active_alerts.filter(alert_type="humidity").count()
    pres_cnt = active_alerts.filter(alert_type="pressure").count()
    total_type_hits = max(1, temp_cnt + hum_cnt + pres_cnt)

    if temp_cnt + hum_cnt + pres_cnt == 0:
        factors = [
            {"label": "درجة الحرارة", "percent": 45},
            {"label": "الضغط", "percent": 30},
            {"label": "الرطوبة", "percent": 25},
        ]
    else:
        t_pct = round((temp_cnt / total_type_hits) * 100)
        p_pct = round((pres_cnt / total_type_hits) * 100)
        h_pct = max(0, 100 - t_pct - p_pct)
        factors = [
            {"label": "درجة الحرارة", "percent": t_pct},
            {"label": "الضغط", "percent": p_pct},
            {"label": "الرطوبة", "percent": h_pct},
        ]

    return {
        "risk_percent": risk_percent,
        "risk_level": risk_level,
        "risk_label": risk_label,
        "eta_text": eta_text,
        "cause_text": cause_text,
        "recommendation": recommendation,
        "factors": factors,
        "active_alerts_count": active_alerts.count(),
        "monitored_sensors_count": sensors_with_limits.count(),
        "latest_alerts": active_alerts.order_by("-created_at")[:3],
    }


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
    equipment_qs = Equipment.objects.filter(factory__in=factories)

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

    free_equipment = Equipment.objects.filter(factory__in=factories, production_line__isnull=True)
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
    factories = _accessible_factories(request.user)
    lines = ProductionLine.objects.filter(factory__in=factories)
    if request.method == "POST":
        eq_name = request.POST.get("eq_name")
        eq_code = request.POST.get("eq_code")
        eq_type = request.POST.get("eq_type")
        eq_line_id = request.POST.get("eq_line")
        eq_location = request.POST.get("eq_location")
        eq_power = request.POST.get("eq_power")
        eq_date = request.POST.get("eq_date")
        dev_id = request.POST.get("device_id")
        dev_method = request.POST.get("device_method") or "manual"
        dev_address = request.POST.get("device_address")

        if not eq_name:
            messages.error(request, "اسم المعدة مطلوب.")
            return redirect("home:add_equipment")

        production_line = lines.filter(id=eq_line_id).first() if eq_line_id else None
        target_factory = (
            production_line.factory
            if production_line and production_line.factory
            else factories.first()
        )

        new_equipment = Equipment.objects.create(
            name=eq_name,
            code=eq_code,
            equipment_type=eq_type,
            location=eq_location,
            power_kw=eq_power if eq_power else None,
            installation_date=eq_date if eq_date else None,
            factory=target_factory,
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
        sensor_mins = request.POST.getlist("sensor_min_normal")
        sensor_maxs = request.POST.getlist("sensor_max_normal")

        for i in range(len(sensor_names)):
            if sensor_names[i].strip():
                min_val = _to_float(sensor_mins[i]) if i < len(sensor_mins) else None
                max_val = _to_float(sensor_maxs[i]) if i < len(sensor_maxs) else None
                Sensor.objects.create(
                    equipment=new_equipment,
                    signal_type=sensor_signals[i] if i < len(sensor_signals) else "analog",
                    name=sensor_names[i].strip(),
                    measurement_type=sensor_kinds[i] if i < len(sensor_kinds) else "",
                    unit=sensor_units[i] if i < len(sensor_units) else "",
                    sensor_model=sensor_models[i] if i < len(sensor_models) else "",
                    min_normal=min_val,
                    max_normal=max_val,
                )

        messages.success(request, "تم حفظ المعدة وحساساتها والحدود الطبيعية بنجاح.")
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
    factories = _accessible_factories(request.user)
    if is_platform_owner(request.user):
        equipments = Equipment.objects.select_related("production_line", "production_line__factory").order_by("-created_at")
        production_lines = ProductionLine.objects.select_related("factory").annotate(
            equipment_count=Count("equipments")
        ).order_by("name")
    else:
        equipments = Equipment.objects.filter(
            Q(factory__in=factories) | Q(production_line__factory__in=factories)
        ).select_related("factory", "production_line", "production_line__factory").distinct().order_by("-created_at")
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
            "factories": factories,
        },
    )


@login_required
def services_list(request):
    return render(request, "home/services.html")


def user_equipments(user):
    qs = Equipment.objects.select_related("factory", "production_line", "production_line__factory")
    if is_platform_owner(user):
        return qs
    factories = _accessible_factories(user)
    return qs.filter(
        Q(factory__in=factories) | Q(production_line__factory__in=factories)
    ).distinct()


@login_required
def realtime_data(request):
    equipments = user_equipments(request.user).order_by("name")
    factories = _accessible_factories(request.user).order_by("name")
    lines = ProductionLine.objects.filter(factory__in=factories).order_by("name")
    prediction = _build_fault_prediction(equipments)
    return render(request, "home/realtime_data.html", {
        "alerts_count": unread_count(request.user),
        "equipments": equipments,
        "factories": factories,
        "lines": lines,
        "prediction": prediction,
        "can_manage_assets": can_add_factory_assets(request.user),
    })


@manager_or_owner_required
@require_POST
def submit_manual_reading(request):
    eq_id = request.POST.get("equipment_id")
    equipment = get_object_or_404(user_equipments(request.user), pk=eq_id)
    target_url = f"{reverse('home:realtime_data')}?equipment={equipment.id}"

    readings_map = {}
    for field_name, key_name in (
        ("manual_temp", "temperature"),
        ("manual_hum", "humidity"),
        ("manual_pres", "pressure"),
    ):
        val = _to_float(request.POST.get(field_name))
        if val is not None:
            readings_map[key_name] = val

    if not readings_map:
        messages.error(request, "أدخل قيمة واحدة على الأقل (حرارة أو رطوبة أو ضغط).")
        return redirect(target_url)

    created_alerts = _apply_equipment_readings(equipment, readings_map)
    if created_alerts:
        messages.warning(request, f"تم حفظ القراءة اليدوية وتوليد {len(created_alerts)} تنبيه جديد.")
    else:
        messages.success(request, "تم حفظ القراءة اليدوية وتحديث بيانات المعدة بنجاح.")

    return redirect(target_url)


@login_required
@require_GET
def realtime_status_api(request):
    eq = get_object_or_404(user_equipments(request.user).prefetch_related("sensors"), pk=request.GET.get("equipment"))
    connected = is_connected(eq)
    if not connected and eq.is_online:
        mark_offline(eq)
    seconds = int((timezone.now() - eq.last_seen).total_seconds()) if eq.last_seen else None
    prediction = _build_fault_prediction(Equipment.objects.filter(pk=eq.pk))

    sensors_meta = {}
    for s in eq.sensors.all():
        key = _map_alert_type(s.measurement_type or s.name)
        sensors_meta[key] = {
            "min_normal": s.min_normal,
            "max_normal": s.max_normal,
            "unit": s.unit,
        }

    eq_alerts = list(
        Alert.objects.filter(source=eq, is_hidden=False, is_resolved=False)
        .order_by("-created_at")[:10]
        .values("id", "message", "severity", "alert_type")
    )

    eq_label = f"{eq.name} ({eq.code})" if eq.code else eq.name
    return JsonResponse({
        "equipment": eq.id,
        "equipment_label": eq_label,
        "device_method": eq.device_method or "manual",
        "connected": connected,
        "never_connected": eq.last_seen is None,
        "seconds_since": seconds,
        "last_readings": eq.last_readings or {},
        "last_reading_at": timezone.localtime(eq.last_reading_at).strftime("%Y-%m-%d %H:%M") if eq.last_reading_at else None,
        "sensors_meta": sensors_meta,
        "alerts": eq_alerts,
        "prediction": {
            "risk_percent": prediction["risk_percent"],
            "risk_level": prediction["risk_level"],
            "risk_label": prediction["risk_label"],
            "eta_text": prediction["eta_text"],
            "cause_text": prediction["cause_text"],
            "recommendation": prediction["recommendation"],
        },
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

    eq = Equipment.objects.prefetch_related("sensors").filter(device_id=device_id).first()
    if not eq:
        return JsonResponse({"ok": False}, status=404)

    readings_map = {}
    if isinstance(data.get("readings"), dict):
        readings_map.update(data["readings"])
    for k in ("temperature", "humidity", "pressure", "vibration", "energy", "value"):
        if k in data:
            readings_map[k] = data[k]

    created_alerts = _apply_equipment_readings(eq, readings_map)
    return JsonResponse({
        "ok": True,
        "alerts_created": len(created_alerts),
    })


@login_required
def ai_assistant(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            user_message = data.get("message", "")
            ai_response_text = ask_gemini_assistant(user_message, user=request.user)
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


@manager_or_owner_required
def edit_factory(request, pk):
    factory = get_object_or_404(_accessible_factories(request.user), pk=pk)
    if request.method == "POST":
        factory_name = (request.POST.get("factory_name") or "").strip()
        factory_location = (request.POST.get("factory_location") or "").strip()

        if not factory_name:
            messages.error(request, "اسم المصنع مطلوب.")
            return redirect("home:edit_factory", pk=factory.pk)

        factory.name = factory_name
        factory.location = factory_location or None
        factory.save()
        messages.success(request, "تم تحديث بيانات المصنع بنجاح.")
        return redirect("home:equipment_list")

    return render(request, "home/edit/edit_factory.html", {"factory": factory})


@manager_or_owner_required
def edit_line(request, pk):
    factories = _accessible_factories(request.user)
    line = get_object_or_404(ProductionLine, pk=pk, factory__in=factories)

    if request.method == "POST":
        line_name = (request.POST.get("line_name") or "").strip()
        line_location = (request.POST.get("line_location") or "").strip()
        factory_id = request.POST.get("factory_id")

        if not line_name:
            messages.error(request, "اسم خط الإنتاج مطلوب.")
            return redirect("home:edit_line", pk=line.pk)

        selected_factory = factories.filter(id=factory_id).first() or line.factory
        line.name = line_name
        line.location = line_location or None
        line.factory = selected_factory
        line.save()
        messages.success(request, "تم تحديث بيانات خط الإنتاج بنجاح.")
        return redirect("home:equipment_list")

    return render(
        request,
        "home/edit/edit_line.html",
        {
            "line": line,
            "factories": factories,
        },
    )


@manager_or_owner_required
def edit_equipment(request, pk):
    allowed_equipments = user_equipments(request.user)
    equipment = get_object_or_404(allowed_equipments, pk=pk)
    lines = ProductionLine.objects.filter(factory__in=_accessible_factories(request.user))

    if request.method == "POST":
        eq_name = (request.POST.get("eq_name") or "").strip()
        eq_code = (request.POST.get("eq_code") or "").strip()
        eq_type = (request.POST.get("eq_type") or "").strip()
        eq_line_id = request.POST.get("eq_line")
        eq_location = (request.POST.get("eq_location") or "").strip()
        eq_power = request.POST.get("eq_power")
        eq_date = request.POST.get("eq_date")
        dev_id = (request.POST.get("device_id") or "").strip()
        dev_method = request.POST.get("device_method") or "manual"
        dev_address = (request.POST.get("device_address") or "").strip()

        if not eq_name:
            messages.error(request, "اسم المعدة مطلوب.")
            return redirect("home:edit_equipment", pk=equipment.pk)

        production_line = lines.filter(id=eq_line_id).first() if eq_line_id else None
        target_factory = (
            production_line.factory
            if production_line and production_line.factory
            else equipment.factory
        )

        equipment.name = eq_name
        equipment.code = eq_code or None
        equipment.equipment_type = eq_type or None
        equipment.factory = target_factory
        equipment.production_line = production_line
        equipment.location = eq_location or None
        equipment.power_kw = _to_float(eq_power) if eq_power else None
        equipment.installation_date = eq_date if eq_date else None
        equipment.device_id = dev_id or None
        equipment.device_method = dev_method
        equipment.device_address = dev_address if dev_method and dev_method != "manual" else None
        equipment.save()

        messages.success(request, "تم تحديث بيانات المعدة بنجاح.")
        return redirect("home:equipment_list")

    return render(
        request,
        "home/edit/edit_equipment.html",
        {
            "equipment": equipment,
            "lines": lines,
        },
    )


@manager_or_owner_required
@require_POST
def delete_factory(request, pk):
    factory = get_object_or_404(_accessible_factories(request.user), pk=pk)
    factory.delete()
    messages.success(request, "تم حذف المصنع بنجاح.")

    if not _accessible_factories(request.user).exists():
        return redirect("home:add_factory")

    return redirect("home:equipment_list")


@manager_or_owner_required
@require_POST
def delete_line(request, pk):
    factories = _accessible_factories(request.user)
    line = get_object_or_404(ProductionLine, pk=pk, factory__in=factories)
    line.delete()
    messages.success(request, "تم حذف خط الإنتاج بنجاح.")
    return redirect("home:equipment_list")


@manager_or_owner_required
@require_POST
def delete_equipment(request, pk):
    equipment = get_object_or_404(user_equipments(request.user), pk=pk)
    equipment.delete()
    messages.success(request, "تم حذف المعدة بنجاح.")
    return redirect("home:equipment_list")