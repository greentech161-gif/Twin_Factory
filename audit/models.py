from django.conf import settings
from django.db import models


class AuditLog(models.Model):
    """سجل العمليات المهمة في النظام."""

    class Source(models.TextChoices):
        MANUAL = "manual", "يدوي"
        AUTO = "auto", "تلقائي"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
        verbose_name="المستخدم",
    )
    # نحفظ اسم المستخدم وقت العملية، عشان يبقى ظاهر حتى لو انحذف الحساب لاحقًا
    user_name = models.CharField(max_length=150, blank=True, verbose_name="اسم المستخدم")
    action = models.CharField(max_length=255, verbose_name="العملية")
    source = models.CharField(
        max_length=10,
        choices=Source.choices,
        default=Source.MANUAL,
        verbose_name="المصدر",
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True, verbose_name="الوقت")

    class Meta:
        verbose_name = "سجل تدقيق"
        verbose_name_plural = "سجل التدقيق"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.action} - {self.user_name or 'النظام'}"