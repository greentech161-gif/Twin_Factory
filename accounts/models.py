from django.conf import settings
from django.db import models


class Profile(models.Model):

    class Role(models.TextChoices):
        WORKER = "worker", "عامل المصنع"
        FACTORY_MANAGER = "factory_manager", "مدير المصنع"
        PLATFORM_OWNER = "platform_owner", "مسؤول المصانع / مالك التطبيق"
        # للتوافق مع أي سجلات قديمة
        OPERATOR = "operator", "عامل المصنع"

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
        max_length=25,
        choices=Role.choices,
        default=Role.WORKER,
        verbose_name="الدور الوظيفي / الصلاحية",
    )

    factory = models.ForeignKey(
        "home.Factory",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_members",
        verbose_name="المصنع",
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

    @property
    def effective_role(self) -> str:
        if self.user.is_superuser or self.role == self.Role.PLATFORM_OWNER:
            return self.Role.PLATFORM_OWNER
        if self.role == self.Role.FACTORY_MANAGER:
            return self.Role.FACTORY_MANAGER
        return self.Role.WORKER