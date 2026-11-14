from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import render

from home.admin_views import super_admin_required

from .models import AuditLog


@super_admin_required
def audit_log(request):
    source = request.GET.get("source", "all")
    q = request.GET.get("q", "").strip()

    logs = AuditLog.objects.all()
    if source in (AuditLog.Source.MANUAL, AuditLog.Source.AUTO):
        logs = logs.filter(source=source)
    if q:
        logs = logs.filter(Q(action__icontains=q) | Q(user_name__icontains=q))

    paginator = Paginator(logs, 50)
    page = paginator.get_page(request.GET.get("page"))

    context = {
        "page": page,
        "source": source,
        "q": q,
        "total": paginator.count,
    }
    return render(request, "audit/audit_log.html", context)