
from django.conf import settings
from django.db import models


class Profile(models.Model):

    class Role(models.TextChoices):
        OPERATOR = "operator", "مشغلة"
        LEADER = "leader", "قائدة"
        ENGINEER = "engineer", "مهندسة G-Tech"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )

    phone = models.CharField(
        max_length=20,
        blank=True,
        verbose_name="رقم الهاتف",
    )

    department = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="القسم",
    )

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.OPERATOR,
        verbose_name="الدور الوظيفي",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاريخ إنشاء الحساب",
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="آخر تحديث",
    )

    class Meta:
        verbose_name = "الملف الشخصي"
        verbose_name_plural = "الملفات الشخصية"

    def __str__(self):
        return f"{self.user.username} - {self.get_role_display()}"