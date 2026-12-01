from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.db import transaction
from django.shortcuts import redirect, render
from django.urls import reverse

from .forms import (
    ProfileDetailsForm,
    RegisterForm,
    UserProfileForm,
)
from .models import Profile
from .permissions import get_user_role


class AccountLoginView(LoginView):
    template_name = "accounts/login.html"
    redirect_authenticated_user = True

    def get_success_url(self):
        role = get_user_role(self.request.user)
        if role == Profile.Role.PLATFORM_OWNER:
            return reverse("home:super_admin")
        if role == Profile.Role.WORKER:
            return reverse("complaints:my_complaints")
        return super().get_success_url()


def register_view(request):
    if request.user.is_authenticated:
        return redirect("accounts:profile")

    if request.method == "POST":
        form = RegisterForm(request.POST)

        if form.is_valid():
            selected_role = form.cleaned_data.get("role", Profile.Role.WORKER)

            with transaction.atomic():
                user = form.save(commit=False)
                if selected_role == Profile.Role.PLATFORM_OWNER:
                    user.is_staff = True
                user.save()

                Profile.objects.update_or_create(
                    user=user,
                    defaults={"role": selected_role},
                )

            login(request, user)
            messages.success(
                request,
                "تم إنشاء حسابك بنجاح وتحديد الصلاحية!",
            )
            if selected_role == Profile.Role.PLATFORM_OWNER:
                return redirect("home:super_admin")
            if selected_role == Profile.Role.FACTORY_MANAGER:
                return redirect("home:dashboard")
            return redirect("complaints:my_complaints")

    else:
        form = RegisterForm()

    return render(
        request,
        "accounts/register.html",
        {"form": form},
    )


@login_required
def profile_view(request):
    default_role = (
        Profile.Role.PLATFORM_OWNER
        if request.user.is_superuser
        else Profile.Role.WORKER
    )
    profile, _ = Profile.objects.get_or_create(
        user=request.user,
        defaults={"role": default_role},
    )
    if request.user.is_superuser and profile.role != Profile.Role.PLATFORM_OWNER:
        profile.role = Profile.Role.PLATFORM_OWNER
        profile.save(update_fields=["role"])

    if request.method == "POST":
        user_form = UserProfileForm(
            request.POST,
            instance=request.user,
        )

        profile_form = ProfileDetailsForm(
            request.POST,
            instance=profile,
        )

        if user_form.is_valid() and profile_form.is_valid():
            with transaction.atomic():
                user_form.save()
                profile_form.save()

            messages.success(
                request,
                "تم تحديث بياناتك بنجاح.",
            )
            return redirect("accounts:profile")

    else:
        user_form = UserProfileForm(instance=request.user)
        profile_form = ProfileDetailsForm(instance=profile)

    return render(
        request,
        "accounts/profile.html",
        {
            "user_form": user_form,
            "profile_form": profile_form,
            "profile": profile,
        },
    )