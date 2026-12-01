from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import render

from .models import AuditLog


def superuser_required(view):
    """صفحة التدقيق: للمستخدم الذي يملك صلاحية superuser فقط، وغيره يحصل على 403."""
    @login_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_superuser:
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapper


@superuser_required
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