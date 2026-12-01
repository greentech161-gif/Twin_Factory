from django.db import models
from django.contrib.auth.models import User


class Factory(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='factories', null=True, blank=True)
    name = models.CharField(max_length=255, verbose_name="اسم المصنع")
    location = models.CharField(max_length=255, blank=True, null=True, verbose_name="موقع المصنع")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "مصنع"
        verbose_name_plural = "المصانع"

    def __str__(self):
        return self.name


class ProductionLine(models.Model):
    factory = models.ForeignKey(Factory, on_delete=models.SET_NULL, null=True, blank=True, related_name='lines', verbose_name="المصنع")
    name = models.CharField(max_length=255, verbose_name="اسم خط الإنتاج")
    location = models.CharField(max_length=255, blank=True, null=True, verbose_name="الموقع")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "خط إنتاج"
        verbose_name_plural = "خطوط الإنتاج"

    def __str__(self):
        return self.name


class Equipment(models.Model):
    name = models.CharField(max_length=255, verbose_name="اسم المعدة")
    code = models.CharField(max_length=100, blank=True, null=True, verbose_name="رمز المعدة / الرقم التسلسلي")
    equipment_type = models.CharField(max_length=100, blank=True, null=True, verbose_name="نوع المعدة")
    location = models.CharField(max_length=255, blank=True, null=True, verbose_name="الموقع داخل المصنع")
    power_kw = models.FloatField(blank=True, null=True, verbose_name="القدرة (kW)")
    installation_date = models.DateField(blank=True, null=True, verbose_name="تاريخ التركيب")
    factory = models.ForeignKey(
    Factory,
    on_delete=models.CASCADE,
    related_name='equipments',
    verbose_name="المصنع",
)
    production_line = models.ForeignKey(ProductionLine, on_delete=models.SET_NULL, null=True, blank=True, related_name='equipments', verbose_name="خط الإنتاج")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    device_id = models.CharField(max_length=100, blank=True, null=True, verbose_name="رقم الجهاز (MAC/ID)")
    device_method = models.CharField(max_length=50, blank=True, null=True, verbose_name="طريقة الربط")
    device_address = models.CharField(max_length=255, blank=True, null=True, verbose_name="العنوان (IP/Topic)")
    last_seen = models.DateTimeField(blank=True, null=True, verbose_name="آخر وقت اتصال")
    is_online = models.BooleanField(default=False, verbose_name="حالة الاتصال (نشط/منقطع)")
    last_readings = models.JSONField(default=dict, blank=True, verbose_name="آخر القراءات")
    last_reading_at = models.DateTimeField(blank=True, null=True, verbose_name="وقت آخر قراءة")

    class Meta:
        verbose_name = "معدة"
        verbose_name_plural = "المعدات"

    def __str__(self):
        return f"{self.name} ({self.code})" if self.code else self.name


class Sensor(models.Model):
    SIGNAL_CHOICES = [
        ('analog', 'تناظري (Analog)'),
        ('digital', 'رقمي (Digital)'),
    ]
    equipment = models.ForeignKey(Equipment, on_delete=models.CASCADE, related_name='sensors', verbose_name="المعدة")

    name = models.CharField(max_length=255, verbose_name="اسم الحساس")
    signal_type = models.CharField(max_length=20, choices=SIGNAL_CHOICES, default='analog', verbose_name="طبيعة الإشارة")
    measurement_type = models.CharField(max_length=100, blank=True, null=True, verbose_name="نوع القياس")
    unit = models.CharField(max_length=50, blank=True, null=True, verbose_name="الوحدة")
    sensor_model = models.CharField(max_length=100, blank=True, null=True, verbose_name="موديل الحساس")
    min_normal = models.FloatField(blank=True, null=True, verbose_name="الحد الأدنى الطبيعي")
    max_normal = models.FloatField(blank=True, null=True, verbose_name="الحد الأعلى الطبيعي")

    class Meta:
        verbose_name = "حساس"
        verbose_name_plural = "الحساسات"

    def __str__(self):
        return f"{self.name} - {self.equipment.name}"


class Alert(models.Model):
    SEVERITY_CHOICES = [
        ('low', 'منخفض'),
        ('medium', 'متوسط'),
        ('high', 'عالي'),
        ('critical', 'حرج'),
    ]

    TYPE_CHOICES = [
        ('temperature', 'حرارة'),
        ('humidity', 'رطوبة'),
        ('pressure', 'ضغط'),
        ('connection', 'انقطاع بيانات الحساس'),
        ('system', 'نظام عام'),
    ]

    alert_type = models.CharField(max_length=50, choices=TYPE_CHOICES, verbose_name="نوع التنبيه")
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES, verbose_name="الخطورة")
    source = models.ForeignKey(Equipment, on_delete=models.CASCADE, related_name='alerts', verbose_name="المصدر (المعدة)")
    message = models.TextField(verbose_name="نص التنبيه")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="وقت التنبيه")
    is_read = models.BooleanField(default=False, verbose_name="حالة القراءة")
    is_resolved = models.BooleanField(default=False, verbose_name="تم حل المشكلة")
    is_hidden = models.BooleanField(default=False, verbose_name="مخفي")

    class Meta:
        verbose_name = "تنبيه"
        verbose_name_plural = "التنبيهات"

    def __str__(self):
        return f"{self.get_severity_display()} - {self.source.name} - {self.get_alert_type_display()}"