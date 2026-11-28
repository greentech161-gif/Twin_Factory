from urllib.parse import quote

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from accounts.permissions import (
    complaint_submitter_required,
    is_platform_owner,
    manager_or_owner_required,
)
from audit.services import log_action

from .forms import ComplaintForm
from .models import Complaint

GTECH_SUPPORT_EMAIL = "info@gtech-a.com"


def _build_complaint_mailto(complaint: Complaint) -> str:
    """بناء رابط بريد إلكتروني إلى G-Tech يحتوي على تفاصيل طلب الصيانة."""
    equipment_name = str(complaint.equipment) if complaint.equipment else "غير محددة"

    line_info = ""
    if complaint.equipment and getattr(complaint.equipment, "production_line", None):
        line = complaint.equipment.production_line
        factory_name = getattr(getattr(line, "factory", None), "name", "")
        line_info = (
            f"\nخط الإنتاج / المصنع: {line.name} - {factory_name}"
            if factory_name
            else f"\nخط الإنتاج: {line.name}"
        )

    reporter_name = complaint.user.get_full_name() or complaint.user.username

    subject = (
        f"طلب صيانة #{complaint.pk} - {complaint.title} "
        f"({complaint.get_priority_display()})"
    )
    body = (
        "السلام عليكم فريق الدعم الفني في G-Tech،\n\n"
        "نرفع إليكم تفاصيل طلب الصيانة التالي للمتابعة والدعم:\n"
        "----------------------------------------\n"
        f"رقم الطلب: #{complaint.pk}\n"
        f"عنوان العطل: {complaint.title}\n"
        f"درجة الأولوية: {complaint.get_priority_display()}\n"
        f"حالة الطلب الحالية: {complaint.get_status_display()}\n"
        f"المعدة المتأثرة: {equipment_name}{line_info}\n"
        f"مقدّم البلاغ: {reporter_name}\n"
        f"تاريخ البلاغ: {complaint.created_at.strftime('%Y/%m/%d - %H:%M')}\n"
        "----------------------------------------\n"
        f"وصف المشكلة:\n{complaint.description}\n\n"
        "وتفضلوا بقبول فائق التحية والتقدير."
    )
    return f"mailto:{GTECH_SUPPORT_EMAIL}?subject={quote(subject)}&body={quote(body)}"


def _manager_complaints_queryset(user):
    """جلب الشكاوي حسب الصلاحية: كل المصانع لمالك التطبيق، أو مصانع المدير."""
    if is_platform_owner(user):
        return Complaint.objects.all()
    profile = getattr(user, "profile", None)
    assigned_factory_id = getattr(profile, "factory_id", None)
    q = Q(equipment__production_line__factory__user=user)
    if assigned_factory_id:
        q |= Q(equipment__production_line__factory_id=assigned_factory_id)
    qs = Complaint.objects.filter(q).distinct()
    if not qs.exists():
        return Complaint.objects.all()
    return qs


@complaint_submitter_required
def submit_complaint(request):
    if request.method == "POST":
        form = ComplaintForm(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            complaint = form.save(commit=False)
            complaint.user = request.user
            complaint.save()
            log_action(
                f"رفع شكوى جديدة (#{complaint.id}): {complaint.title}",
                user=request.user,
            )
            messages.success(request, "تم إرسال الشكوى بنجاح.")
            return redirect("complaints:my_complaints")
    else:
        form = ComplaintForm(user=request.user)

    return render(request, "complaints/submit.html", {"form": form})


@login_required
def my_complaints(request):
    status = request.GET.get("status", "all")
    if status not in Complaint.Status.values:
        status = "all"
    base = Complaint.objects.filter(user=request.user)

    counts = base.aggregate(
        total=Count("id"),
        new=Count("id", filter=Q(status=Complaint.Status.NEW)),
        in_progress=Count("id", filter=Q(status=Complaint.Status.IN_PROGRESS)),
        done=Count("id", filter=Q(status=Complaint.Status.DONE)),
    )

    complaints = base.select_related("equipment")
    if status in Complaint.Status.values:
        complaints = complaints.filter(status=status)

    context = {
        "complaints": complaints,
        "status": status,
        "counts": counts,
    }
    return render(request, "complaints/list.html", context)


@login_required
def complaint_detail(request, pk):
    complaint = get_object_or_404(
        Complaint.objects.select_related("equipment"),
        pk=pk,
        user=request.user,
    )
    return render(request, "complaints/detail.html", {"complaint": complaint})


# ==========================================
# واجهات مدير المصنع لإدارة طلبات الصيانة
# ==========================================

@manager_or_owner_required
def manager_complaints(request):
    status = request.GET.get("status", "all")
    priority = request.GET.get("priority", "all")
    query = request.GET.get("q", "").strip()

    base = _manager_complaints_queryset(request.user)

    counts = base.aggregate(
        total=Count("id"),
        new=Count("id", filter=Q(status=Complaint.Status.NEW)),
        in_progress=Count("id", filter=Q(status=Complaint.Status.IN_PROGRESS)),
        done=Count("id", filter=Q(status=Complaint.Status.DONE)),
        critical=Count(
            "id",
            filter=Q(priority=Complaint.Priority.CRITICAL) & ~Q(status=Complaint.Status.DONE),
        ),
    )

    complaints = list(
        base.select_related(
            "user",
            "equipment",
            "equipment__production_line",
            "equipment__production_line__factory",
        )
    )

    if status in Complaint.Status.values:
        complaints = [c for c in complaints if c.status == status]

    if priority in Complaint.Priority.values:
        complaints = [c for c in complaints if c.priority == priority]

    if query:
        q_lower = query.lower()
        complaints = [
            c
            for c in complaints
            if q_lower in (c.title or "").lower()
            or q_lower in (c.description or "").lower()
            or q_lower in (getattr(c.equipment, "name", "") or "").lower()
            or q_lower in (c.user.username or "").lower()
            or q_lower in (c.user.get_full_name() or "").lower()
        ]

    for c in complaints:
        c.gtech_mailto = _build_complaint_mailto(c)

    context = {
        "complaints": complaints,
        "status": status,
        "priority": priority,
        "query": query,
        "counts": counts,
        "status_choices": Complaint.Status.choices,
        "priority_choices": Complaint.Priority.choices,
        "gtech_email": GTECH_SUPPORT_EMAIL,
    }
    return render(request, "complaints/manager_list.html", context)


@manager_or_owner_required
def manager_complaint_detail(request, pk):
    base = _manager_complaints_queryset(request.user)
    complaint = get_object_or_404(
        base.select_related(
            "user",
            "equipment",
            "equipment__production_line",
            "equipment__production_line__factory",
        ),
        pk=pk,
    )
    gtech_mailto = _build_complaint_mailto(complaint)
    return render(
        request,
        "complaints/manager_detail.html",
        {
            "complaint": complaint,
            "status_choices": Complaint.Status.choices,
            "gtech_mailto": gtech_mailto,
            "gtech_email": GTECH_SUPPORT_EMAIL,
        },
    )


@manager_or_owner_required
@require_POST
def update_complaint_status(request, pk):
    base = _manager_complaints_queryset(request.user)
    complaint = get_object_or_404(base, pk=pk)
    new_status = request.POST.get("status")

    if new_status in Complaint.Status.values and new_status != complaint.status:
        old_display = complaint.get_status_display()
        complaint.status = new_status
        complaint.save(update_fields=["status", "updated_at"])
        log_action(
            f"تحديث حالة طلب الصيانة (#{complaint.id}) من '{old_display}' إلى '{complaint.get_status_display()}'",
            user=request.user,
        )
        messages.success(
            request,
            f"تم تحديث حالة الطلب #{complaint.id} إلى ({complaint.get_status_display()}).",
        )

    next_url = request.POST.get("next")
    if next_url:
        return redirect(next_url)
    return redirect("complaints:manager_detail", pk=complaint.pk)