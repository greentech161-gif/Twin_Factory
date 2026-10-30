# from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse
from django.shortcuts import render
from datetime import timedelta

from . import services
from .pdf_invoice import build_invoice_pdf

FACTORY_FALLBACK = "مصنع جي - تك"   # يُستخدم فقط إذا لم يوجد اسم شركة في القراءات


# @login_required
def invoice_page(request):
    company = services.resolve_company(request)
    context = {
        "page_title": "الفاتورة والأرشيف الشهري",
        "factory_name": company or FACTORY_FALLBACK,
        "invoice_data": {
            "company": company,
            "months": services.build_months(company),   # الأحدث أولاً
        },
    }
    return render(request, "billing/invoice.html", context)


# @login_required
def invoice_pdf(request):
    """/billing/pdf/?month=2026-09&company=..."""
    company = services.resolve_company(request)
    months = services.build_months(company)
    i = next((n for n, m in enumerate(months) if m["key"] == request.GET.get("month")), None)
    if i is None:
        raise Http404("شهر غير موجود")

    m = months[i]
    prev = months[i + 1] if i + 1 < len(months) else None   # الشهر الأقدم
    delta = ((m["kwh"] - prev["kwh"]) / prev["kwh"] * 100) if prev and prev["kwh"] else None
    issue = services.issue_date_for(m["key"])

    pdf = build_invoice_pdf({
        "invoice_no": f"GT-{m['key']}-001",
        "issue_date": issue.strftime("%d/%m/%Y"),
        "due_date": (issue + timedelta(days=15)).strftime("%d/%m/%Y"),
        "period": m["label"],
        "customer": {"name": company or FACTORY_FALLBACK, "scope": "كل خطوط الإنتاج والمعدات"},
        "lines": services.invoice_lines(m),
        "total_hours": m["hours"]["total"],
        "delta_pct": delta,
        "iso_timestamp": issue.strftime("%Y-%m-%dT09:00:00Z"),
    })

    resp = HttpResponse(pdf, content_type="application/pdf")
    resp["Content-Disposition"] = f'attachment; filename="invoice-{m["key"]}.pdf"'
    return resp