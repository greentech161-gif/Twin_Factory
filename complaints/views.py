from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from audit.services import log_action

from .forms import ComplaintForm
from .models import Complaint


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