
from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.core.validators import RegexValidator

from .models import Profile

User = get_user_model()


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

    class Meta:
        model = User
        fields = (
            "username",
            "first_name",
            "last_name",
            "email",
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