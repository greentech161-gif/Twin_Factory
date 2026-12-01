from django.conf import settings
from django.db import models


class Complaint(models.Model):
    """شكوى / طلب صيانة يرفعه عامل المصنع، ويراه المدير وG-Tech."""

    class Priority(models.TextChoices):
        LOW = "low", "منخفضة"
        MEDIUM = "medium", "متوسطة"
        HIGH = "high", "عالية"
        CRITICAL = "critical", "حرجة"

    class Status(models.TextChoices):
        NEW = "new", "جديدة"
        IN_PROGRESS = "in_progress", "قيد المعالجة"
        DONE = "done", "تمت"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="complaints",
        verbose_name="مقدّم الشكوى",
    )
    equipment = models.ForeignKey(
        "home.Equipment",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="complaints",
        verbose_name="المعدة",
    )
    title = models.CharField(max_length=200, verbose_name="العنوان")
    description = models.TextField(verbose_name="الوصف")
    priority = models.CharField(
        max_length=10,
        choices=Priority.choices,
        default=Priority.MEDIUM,
        verbose_name="الأولوية",
    )
    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.NEW,
        verbose_name="الحالة",
    )
    image = models.ImageField(
        upload_to="complaints/%Y/%m/",
        blank=True,
        null=True,
        verbose_name="صورة",
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاريخ الإنشاء")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="آخر تحديث")

    class Meta:
        verbose_name = "شكوى"
        verbose_name_plural = "الشكاوي"
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "status"])]

    def __str__(self):
        return f"{self.title} - {self.get_status_display()}"