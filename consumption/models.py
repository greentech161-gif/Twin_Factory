from django.db import models


class ConsumptionReading(models.Model):
    """قراءة استهلاك طاقة لمكوّن واحد، مرتبطة بفترة زمنية."""

    PERIOD_CHOICES = [
        ('day', 'يوم'),
        ('week', 'أسبوع'),
        ('month', 'شهر'),
    ]

    company_name = models.CharField(max_length=200, verbose_name='اسم الشركة', default='')
    equipment_name = models.CharField(max_length=200, verbose_name='اسم المعدة')
    component_name = models.CharField(max_length=200, verbose_name='اسم المكوّن')
    component_id = models.CharField(max_length=50, verbose_name='الرقم التعريفي للمكوّن')

    period = models.CharField(max_length=10, choices=PERIOD_CHOICES, default='week', verbose_name='الفترة')
    date = models.DateField(verbose_name='تاريخ القراءة')

    consumption_kwh = models.FloatField(verbose_name='الاستهلاك (kWh)')
    cost_sar = models.FloatField(default=0, verbose_name='التكلفة التقديرية (ر.س)')
    change_percent = models.FloatField(default=0, verbose_name='نسبة التغيّر %')

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'قراءة استهلاك'
        verbose_name_plural = 'قراءات الاستهلاك'
        ordering = ['-date']

    def __str__(self):
        return f"{self.component_name} - {self.date} - {self.consumption_kwh} kWh"