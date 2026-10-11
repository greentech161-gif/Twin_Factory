
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.db import transaction
from django.shortcuts import redirect, render

from .forms import (
    RegisterForm,
    UserProfileForm,
    ProfileDetailsForm,
)
from .models import Profile


class AccountLoginView(LoginView):
    template_name = "accounts/login.html"
    redirect_authenticated_user = True


def register_view(request):
    if request.user.is_authenticated:
        return redirect("accounts:profile")

    if request.method == "POST":
        form = RegisterForm(request.POST)

        if form.is_valid():
            with transaction.atomic():
                user = form.save()

                Profile.objects.create(user=user)

            login(request, user)
            messages.success(
                request,
                "تم إنشاء حسابك بنجاح، حياك الله!"
            )
            return redirect("accounts:profile")

    else:
        form = RegisterForm()

    return render(
        request,
        "accounts/register.html",
        {"form": form},
    )


@login_required
def profile_view(request):
    profile, _ = Profile.objects.get_or_create(
        user=request.user
    )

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
                "تم تحديث بياناتك بنجاح."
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