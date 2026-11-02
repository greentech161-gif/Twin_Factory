"""
يحوّل معدة واحدة (Equipment) إلى dict يفهمه pdf_report.py.
التقرير بيانات المعدة + الحساسات + ربط الجهاز فقط (بدون استهلاك).

⚠️ حقول المعدة مأخوذة من equipment.html عندك (name, code, equipment_type,
production_line, location, power_kw, installation_date, created_at).
أما الحساسات والجهاز فلم أرَ موديلاتهم، فأسماء الحقول تخمين، وكل مكان
يحتاج مراجعة معلّم بـ  # ADAPT .
"""
from __future__ import annotations

from django.utils import timezone

DASH = "—"

KIND_AR = {"temperature": "حرارة", "humidity": "رطوبة", "pressure": "ضغط",
           "vibration": "اهتزاز", "energy": "استهلاك الكهرباء", "flow": "تدفق", "run": "حالة التشغيل"}
SIGNAL_AR = {"analog": "تناظري", "digital": "رقمي"}
METHOD_AR = {"manual": "يدوي", "mqtt": "MQTT", "modbus": "Modbus TCP", "http": "HTTP API"}


def _first(obj, names, default=None):
    """أول حقل موجود وغير فارغ من قائمة أسماء محتملة."""
    for n in names:
        v = getattr(obj, n, None)
        if callable(v) and n.startswith("get_"):
            v = v()
        if v not in (None, ""):
            return v
    return default


def _date(d):
    return d.strftime("%Y/%m/%d") if d else DASH


def _collect_sensors(equipment):
    rel = getattr(equipment, "sensors", None)          # ADAPT: related_name للحساسات
    out = []
    for s in (rel.all() if rel is not None else []):
        kind = str(_first(s, ["kind", "sensor_kind", "measurement"], ""))
        signal = str(_first(s, ["signal", "signal_type"], ""))
        out.append({
            "name": str(_first(s, ["name", "sensor_name"], DASH)),
            "kind": KIND_AR.get(kind, kind or DASH),
            "signal": SIGNAL_AR.get(signal, signal or DASH),
            "unit": str(_first(s, ["unit"], DASH)),
            "model": str(_first(s, ["model", "sensor_model"], DASH)),
        })
    return out


def _collect_device(equipment):
    dev = getattr(equipment, "device", None)           # ADAPT: OneToOne اسمه device؟
    if dev is None and hasattr(equipment, "devices"):  # أو related_name="devices"
        dev = equipment.devices.first()
    if dev is None:
        return None
    method = str(_first(dev, ["method", "device_method"], ""))
    return {
        "id": str(_first(dev, ["device_id", "mac", "identifier"], DASH)),
        "method": METHOD_AR.get(method, method or DASH),
        "address": "" if method == "manual" else str(_first(dev, ["address", "device_address", "topic"], "")),
    }


def collect_report_data(equipment) -> dict:
    today = timezone.localdate()
    code = _first(equipment, ["code"], "")
    line = getattr(equipment, "production_line", None)
    power = getattr(equipment, "power_kw", None)
    return {
        "report_no": f"EQ-{code or equipment.pk}-{today:%Y%m%d}",
        "issued": _date(today),
        "equipment": {
            "name": str(equipment.name),
            "code": str(code) if code else "بدون رمز",
            "type": str(_first(equipment, ["equipment_type"], "غير محدد")),
            "line": str(line.name) if line else "بدون خط",
            "location": str(_first(equipment, ["location"], "غير محدد")),
            "power": f"kW {float(power):g}" if power else "غير محددة",
            "installed": _date(getattr(equipment, "installation_date", None)),
            "added": _date(getattr(equipment, "created_at", None)),
        },
        "sensors": _collect_sensors(equipment),
        "device": _collect_device(equipment),
    }
