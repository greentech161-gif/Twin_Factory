"""
billing/tariffs.py
حساب تكلفة الكهرباء بالشرائح + رسم الخدمة + (الضريبة تُضاف في pdf_invoice).

⚠️ الشرائح هنا للقطاع السكني كما أرسلتها. المصانع غالبًا تُحاسَب بتعرفة القطاع
الصناعي/التجاري، فعدّل TARIFFS أدناه إذا اختلفت (مكان التعديل الوحيد).
"""
from datetime import date
from decimal import Decimal as D, ROUND_HALF_UP

from django.conf import settings

VAT_RATE = D("0.15")

# كل تعرفة تسري من تاريخ معيّن. tiers = [(حد الشريحة بالكيلوواط/شهر, السعر ر.س/kWh)]، و None = ما زاد.
TARIFFS = [
    {
        "code": "residential_2026",
        "effective_from": date(2000, 1, 1),
        "tiers": [(6000, D("0.18")), (None, D("0.30"))],
    },
    {
        "code": "residential_2027",          # تبدأ 1 يناير 2027
        "effective_from": date(2027, 1, 1),
        "tiers": [(6000, D("0.21")), (None, D("0.33"))],
    },
]


def q2(v):
    return D(v).quantize(D("0.01"), ROUND_HALF_UP)


def service_fee():
    """الرسم الثابت الشهري (حسب سعة العداد/القاطع). يُضبط من settings.BILLING_SERVICE_FEE."""
    return q2(D(str(getattr(settings, "BILLING_SERVICE_FEE", "0"))))


def tariff_for(month_start):
    active = [t for t in TARIFFS if t["effective_from"] <= month_start]
    return max(active, key=lambda t: t["effective_from"])


def energy_cost(kwh, tiers):
    remaining, cost, prev_cap = D(str(kwh)), D("0"), D("0")
    for cap, price in tiers:
        if cap is None:
            portion = remaining
        else:
            portion = min(remaining, D(cap) - prev_cap)
            prev_cap = D(cap)
        cost += portion * price
        remaining -= portion
        if remaining <= 0:
            break
    return q2(cost)


def bill(kwh, month_start):
    """يرجع تفاصيل الفاتورة قبل الضريبة لشهر معيّن."""
    t = tariff_for(month_start)
    energy = energy_cost(kwh, t["tiers"])
    fee = service_fee()
    return {
        "tariff_code": t["code"],
        "energy_cost": float(energy),
        "service_fee": float(fee),
        "subtotal": float(energy + fee),
    }
