# from django.contrib.auth.decorators import login_required
from django.shortcuts import render

# ------------------------------------------------------------------
# بيانات تجريبية للفرونت فقط.
# لاحقاً نستبدلها باستعلام من الـ models (القراءات → الاستهلاك → الفاتورة)
# مع الحفاظ على نفس شكل الـ dict حتى ما نغيّر الـ JS.
# ------------------------------------------------------------------
TARIFF_SAR_PER_KWH = 1.5

MOCK_MONTHS = [
    {
        "key": "2026-09", "label": "سبتمبر 2026",
        "kwh": 3240, "cost": 4860,
        "breakdown": [
            {"name": "موتور رئيسي", "kwh": 1680},
            {"name": "سخان تسخين", "kwh": 1120},
            {"name": "بلية رقم 37", "kwh": 210},
            {"name": "باقي المكونات", "kwh": 230},
        ],
        "hours": {"total": 612, "items": [
            {"name": "درفلة صلب رقم 1", "hours": 288},
            {"name": "قاطعة ساخنة", "hours": 190},
            {"name": "ناقل رفع الشرائح", "hours": 134},
        ]},
        "alerts": {"count": 7, "items": [
            {"title": "اهتزاز غير طبيعي – موتور رئيسي", "when": "٢٢ سبتمبر", "level": "critical"},
            {"title": "ارتفاع حرارة – بلية رقم 37", "when": "١٨ سبتمبر", "level": "warning"},
            {"title": "صيانة وقائية – سخان تسخين", "when": "٩ سبتمبر", "level": "info"},
        ]},
        "storage": {"size_gb": 2.1, "readings": "1.9 مليون قراءة", "retention": "24 شهراً"},
    },
    {
        "key": "2026-08", "label": "أغسطس 2026", "kwh": 2910, "cost": 4365,
        "breakdown": [
            {"name": "موتور رئيسي", "kwh": 1540}, {"name": "سخان تسخين", "kwh": 1010},
            {"name": "بلية رقم 37", "kwh": 190}, {"name": "باقي المكونات", "kwh": 170},
        ],
        "hours": {"total": 574, "items": [{"name": "درفلة صلب رقم 1", "hours": 270}, {"name": "قاطعة ساخنة", "hours": 180}, {"name": "ناقل رفع الشرائح", "hours": 124}]},
        "alerts": {"count": 4, "items": [{"title": "ارتفاع حرارة – سخان تسخين", "when": "١٤ أغسطس", "level": "warning"}]},
        "storage": {"size_gb": 1.9, "readings": "1.7 مليون قراءة", "retention": "24 شهراً"},
    },
    {
        "key": "2026-07", "label": "يوليو 2026", "kwh": 3105, "cost": 4658,
        "breakdown": [
            {"name": "موتور رئيسي", "kwh": 1610}, {"name": "سخان تسخين", "kwh": 1070},
            {"name": "بلية رقم 37", "kwh": 200}, {"name": "باقي المكونات", "kwh": 225},
        ],
        "hours": {"total": 598, "items": [{"name": "درفلة صلب رقم 1", "hours": 281}, {"name": "قاطعة ساخنة", "hours": 188}, {"name": "ناقل رفع الشرائح", "hours": 129}]},
        "alerts": {"count": 5, "items": [{"title": "اهتزاز مرتفع – موتور رئيسي", "when": "٣ يوليو", "level": "warning"}]},
        "storage": {"size_gb": 2.0, "readings": "1.8 مليون قراءة", "retention": "24 شهراً"},
    },
    {
        "key": "2026-06", "label": "يونيو 2026", "kwh": 2860, "cost": 4290,
        "breakdown": [
            {"name": "موتور رئيسي", "kwh": 1490}, {"name": "سخان تسخين", "kwh": 990},
            {"name": "بلية رقم 37", "kwh": 185}, {"name": "باقي المكونات", "kwh": 195},
        ],
        "hours": {"total": 561, "items": [{"name": "درفلة صلب رقم 1", "hours": 262}, {"name": "قاطعة ساخنة", "hours": 175}, {"name": "ناقل رفع الشرائح", "hours": 124}]},
        "alerts": {"count": 3, "items": []},
        "storage": {"size_gb": 1.8, "readings": "1.6 مليون قراءة", "retention": "24 شهراً"},
    },
]


#@login_required
def invoice_page(request):
    context = {
        "page_title": "الفاتورة والأرشيف الشهري",
        "factory_name": "مصنع الدلتا للصلب",
        "invoice_data": {
            "tariff": TARIFF_SAR_PER_KWH,
            "months": MOCK_MONTHS,  # الأحدث أولاً
        },
    }
    return render(request, "billing/invoice.html", context)
