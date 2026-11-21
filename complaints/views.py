from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from audit.services import log_action

from .forms import ComplaintForm
from .models import Complaint


def _manager_complaints_queryset(user):
    """جلب جميع الشكاوي التابعة لمصانع المدير (أو المرفوعة ضمن نطاقه)."""
    if user.is_staff or user.is_superuser:
        return Complaint.objects.all()
    return Complaint.objects.filter(
        Q(equipment__production_line__factory__user=user) | Q(user=user)
    ).distinct()


@login_required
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

@login_required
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
        critical=Count("id", filter=Q(priority=Complaint.Priority.CRITICAL) & ~Q(status=Complaint.Status.DONE)),
    )

    complaints = base.select_related(
        "user",
        "equipment",
        "equipment__production_line",
        "equipment__production_line__factory",
    )

    if status in Complaint.Status.values:
        complaints = complaints.filter(status=status)

    if priority in Complaint.Priority.values:
        complaints = complaints.filter(priority=priority)

    if query:
        complaints = complaints.filter(
            Q(title__icontains=query)
            | Q(description__icontains=query)
            | Q(equipment__name__icontains=query)
            | Q(user__username__icontains=query)
        )

    context = {
        "complaints": complaints,
        "status": status,
        "priority": priority,
        "query": query,
        "counts": counts,
        "status_choices": Complaint.Status.choices,
        "priority_choices": Complaint.Priority.choices,
    }
    return render(request, "complaints/manager_list.html", context)


@login_required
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
    return render(
        request,
        "complaints/manager_detail.html",
        {
            "complaint": complaint,
            "status_choices": Complaint.Status.choices,
        },
    )


@login_required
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
        messages.success(request, f"تم تحديث حالة الطلب #{complaint.id} إلى ({complaint.get_status_display()}).")

    next_url = request.POST.get("next")
    if next_url:
        return redirect(next_url)
    return redirect("complaints:manager_detail", pk=complaint.pk)