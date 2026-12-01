from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

from .models import Profile

User = get_user_model()

REGISTRATION_ROLE_CHOICES = (
    (Profile.Role.WORKER, "عامل المصنع"),
    (Profile.Role.FACTORY_MANAGER, "مدير المصنع"),
    (Profile.Role.PLATFORM_OWNER, "مسؤول المصانع / مالك التطبيق"),
)


class RegisterForm(UserCreationForm):
    first_name = forms.CharField(
        label="الاسم الأول",
        max_length=150,
        required=True,
    )

    last_name = forms.CharField(
        label="اسم العائلة",
        max_length=150,
        required=True,
    )

    email = forms.EmailField(
        label="البريد الإلكتروني",
        required=True,
    )

    role = forms.ChoiceField(
        label="الصلاحية / الدور",
        choices=REGISTRATION_ROLE_CHOICES,
        initial=Profile.Role.WORKER,
        required=True,
    )

    class Meta:
        model = User
        fields = (
            "username",
            "first_name",
            "last_name",
            "email",
            "role",
            "password1",
            "password2",
        )

        labels = {
            "username": "اسم المستخدم",
            "password1": "كلمة المرور",
            "password2": "تأكيد كلمة المرور",
        }

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()

        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                "هذا البريد الإلكتروني مسجل مسبقًا."
            )

        return email

    def clean_role(self):
        role = self.cleaned_data.get("role")
        valid_roles = {choice[0] for choice in REGISTRATION_ROLE_CHOICES}
        if role not in valid_roles:
            return Profile.Role.WORKER
        return role


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("first_name", "last_name", "email")

        labels = {
            "first_name": "الاسم الأول",
            "last_name": "اسم العائلة",
            "email": "البريد الإلكتروني",
        }

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()

        if User.objects.filter(
            email__iexact=email
        ).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError(
                "هذا البريد الإلكتروني مستخدم لحساب آخر."
            )

        return email


class ProfileDetailsForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ("phone", "department")

        labels = {
            "phone": "رقم الهاتف",
            "department": "القسم",
        }

        widgets = {
            "phone": forms.TextInput(
                attrs={"placeholder": "05xxxxxxxx"}
            ),
            "department": forms.TextInput(
                attrs={"placeholder": "مثال: خط الإنتاج الأول"}
            ),
        }