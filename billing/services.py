"""
billing/services.py
يحوّل قراءات ConsumptionReading إلى نفس شكل الـ dict الذي يتوقعه invoice.js
(الأحدث أولاً) — فلا يتغير الـ JS.
"""
import calendar
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal as D

from django.conf import settings
from django.db.models import Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from consumption.models import ConsumptionReading
from . import tariffs

AR_MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
             "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]
MAX_MONTHS = 12      # كم شهرًا يظهر في الأرشيف
TOP_COMPONENTS = 5   # الباقي يُجمع في "باقي المكونات"


def resolve_company(request):
    """?company=...  ←  settings.BILLING_COMPANY  ←  أول شركة في القراءات."""
    name = request.GET.get("company")
    if name:
        return name
    default = getattr(settings, "BILLING_COMPANY", "")
    if default:
        return default
    return (ConsumptionReading.objects.order_by("company_name")
            .values_list("company_name", flat=True).distinct().first()) or ""


def operating_hours(company, month_start):
    """
    ساعات التشغيل لكل معدة.
    ConsumptionReading لا يحتوي ساعات تشغيل، فهذه الدالة تنتظر مصدر الساعات
    (مثلاً موديل الأجهزة/الحساسات). حاليًا ترجع فارغًا.
    المطلوب منها:  {"total": 612, "items": [{"name": "درفلة صلب رقم 1", "hours": 288}, ...]}
    """
    return {"total": None, "items": []}


def build_months(company):
    today = timezone.localdate()
    rows = (ConsumptionReading.objects
            .filter(company_name=company, period="day")   # قراءات اليوم فقط حتى لا يتكرر العدّ مع الأسبوع/الشهر
            .annotate(m=TruncMonth("date"))
            .values("m", "component_name")
            .annotate(kwh=Sum("consumption_kwh"))
            .order_by())

    per_month = defaultdict(lambda: defaultdict(float))
    for r in rows:
        per_month[r["m"]][r["component_name"]] += r["kwh"] or 0

    keys = sorted(per_month, reverse=True)[:MAX_MONTHS]
    if not keys:                       # لا توجد بيانات: شهر حالي فارغ حتى لا تنكسر الصفحة
        keys = [today.replace(day=1)]

    months = []
    for start in keys:
        comps = sorted(per_month[start].items(), key=lambda kv: kv[1], reverse=True)
        total = sum(v for _, v in comps)
        breakdown = [{"name": n, "kwh": round(v, 1)} for n, v in comps[:TOP_COMPONENTS]]
        rest = sum(v for _, v in comps[TOP_COMPONENTS:])
        if rest > 0:
            breakdown.append({"name": "باقي المكونات", "kwh": round(rest, 1)})

        b = tariffs.bill(total, start)
        is_current = (start.year, start.month) == (today.year, today.month)
        months.append({
            "key": start.strftime("%Y-%m"),
            "label": f"{AR_MONTHS[start.month - 1]} {start.year}",
            "kwh": round(total, 1),
            "cost": b["subtotal"],            # قبل الضريبة (الضريبة تُضاف في ملف PDF)
            "bill": b,
            "breakdown": breakdown,
            "hours": operating_hours(company, start),
            "status": "draft" if is_current else "issued",
        })
    return months


def issue_date_for(key, today=None):
    """الشهر الجاري: تاريخ اليوم. الشهر المنتهي: أول يوم في الشهر التالي (ثابت لا يتغير)."""
    today = today or timezone.localdate()
    y, m = map(int, key.split("-"))
    last = date(y, m, calendar.monthrange(y, m)[1])
    return today if today <= last else last + timedelta(days=1)


def invoice_lines(month):
    """بنود الفاتورة: تكلفة الطاقة موزعة على المكونات بنسبة استهلاكها + رسم الخدمة."""
    items = month["breakdown"]
    total = sum(D(str(i["kwh"])) for i in items)
    energy = D(str(month["bill"]["energy_cost"]))
    lines, allocated = [], D("0")
    for i in items:
        amt = tariffs.q2(energy * D(str(i["kwh"])) / total) if total else D("0")
        allocated += amt
        lines.append({"name": i["name"], "kwh": i["kwh"], "amount": amt})
    if lines:                                    # فرق التقريب يذهب لأكبر بند
        lines[0]["amount"] += energy - allocated
    fee = D(str(month["bill"]["service_fee"]))
    if fee > 0:
        lines.append({"name": "رسم الخدمة الشهري", "kwh": None, "amount": fee})
    return [{**l, "amount": float(l["amount"])} for l in lines]
