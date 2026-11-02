"""
أضف هذه الدالة في home/views.py (أو استورد الملف) ثم اربطها في home/urls.py:

    from . import report_view
    path("equipment/<int:pk>/report/", report_view.equipment_report_pdf, name="equipment_report"),
"""
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone

from .models import Equipment                  # ADAPT لو الموديل في مكان آخر
from .pdf_report import build_equipment_report
from .report_data import collect_report_data


def user_equipment(user):
    """
    ⚠️ أمني: استخدم نفس الفلترة اللي تستخدمها صفحة قائمة المعدات عندك
    (المعدات الخاصة بالمستخدم/مصنعه فقط)، مثلاً:
        return Equipment.objects.filter(owner=user)
    وإلا يقدر أي مستخدم يحمّل تقرير معدة غيره بتغيير الرقم في الرابط.
    """
    return Equipment.objects.all()


@login_required
def equipment_report_pdf(request, pk):
    equipment = get_object_or_404(user_equipment(request.user), pk=pk)
    pdf = build_equipment_report(collect_report_data(equipment))
    filename = f"equipment-report-{pk}-{timezone.localdate():%Y%m%d}.pdf"
    response = HttpResponse(pdf, content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response
