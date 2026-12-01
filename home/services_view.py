"""
أضف الدالة في home/views.py (أو استورد الملف)، ثم في home/urls.py:

    from . import services_view
    path("services/", services_view.services, name="services"),
"""
from urllib.parse import quote

from django.shortcuts import render

CONTACT_EMAIL = "info@gtech-a.com"

# slug = اسم ملف الصورة: static/img/services/<slug>.jpg
# ✏️ النصوص الوصفية صياغة مبدئية عامة، عدّلها حسب ما تريد.
SERVICES = [
    {"slug": "industrial-automation", "icon": "building-factory-2",
     "title": "حلول الأتمتة الصناعية",
     "desc": "تصميم وتنفيذ أنظمة التحكم والأتمتة لخطوط الإنتاج والمصانع."},
    {"slug": "instruments", "icon": "gauge",
     "title": "أجهزة القياس والأتمتة",
     "desc": "توريد وتركيب أجهزة القياس والحساسات ومعدات الأتمتة."},
    {"slug": "panels", "icon": "bolt",
     "title": "تصنيع اللوحات الكهربائية",
     "desc": "تصنيع لوحات التحكم والتوزيع الكهربائية حسب متطلبات المشروع."},
    {"slug": "operation-maintenance", "icon": "tools",
     "title": "التشغيل والصيانة",
     "desc": "تشغيل المعدات وصيانتها دورياً لضمان استمرارية الإنتاج."},
    {"slug": "electromechanical", "icon": "settings",
     "title": "الإنشاءات الكهروميكانيكية",
     "desc": "تنفيذ الأعمال الكهربائية والميكانيكية للمنشآت الصناعية."},
    {"slug": "resident-engineers", "icon": "helmet",
     "title": "توفير المهندسين المقيمين",
     "desc": "مهندسون مقيمون في موقع العمل لدعم التشغيل والصيانة."},
]


def _mailto(subject: str) -> str:
    return f"mailto:{CONTACT_EMAIL}?subject={quote(subject)}"


def services(request):
    cards = [dict(s, mailto=_mailto(f"استفسار عن: {s['title']}")) for s in SERVICES]
    return render(request, "home/services.html", {
        "services": cards,
        "contact_email": CONTACT_EMAIL,
        "contact_mailto": _mailto("استفسار عن مشروع"),
    })
