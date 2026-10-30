from django.db import models

class ProductionLine(models.Model):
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
    production_line = models.ForeignKey(ProductionLine, on_delete=models.SET_NULL, null=True, blank=True, related_name='equipments', verbose_name="خط الإنتاج")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "معدة"
        verbose_name_plural = "المعدات"

    def __str__(self):
        return f"{self.name} ({self.code})" if self.code else self.name