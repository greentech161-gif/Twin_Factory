import random
from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from consumption.models import ConsumptionReading


class Command(BaseCommand):
    help = 'يولّد بيانات استهلاك تجريبية (يوم/أسبوع/شهر) لعدة معدات'

    def handle(self, *args, **options):
        equipments = [
            {
                'name': 'درفلة صلب رقم 1',
                'components': [
                    {'name': 'موتور رئيسي', 'id': 'MTR-01', 'base': 412},
                    {'name': 'سخان تسخين', 'id': 'HTR-01', 'base': 295},
                    {'name': 'مروحة التبريد', 'id': 'FAN-01', 'base': 63},
                    {'name': 'بلية رقم 37', 'id': 'BRG-37', 'base': 58},
                ],
            },
            {
                'name': 'قاطعة ساخنة',
                'components': [
                    {'name': 'موتور القطع', 'id': 'MTR-02', 'base': 350},
                    {'name': 'سخان القاطعة', 'id': 'HTR-02', 'base': 210},
                    {'name': 'بلية رقم 12', 'id': 'BRG-12', 'base': 45},
                ],
            },
        ]

        today = timezone.now().date()
        created_count = 0

        def make_reading(equipment_name, comp, period, date, multiplier):
            variation = random.uniform(-0.15, 0.15)
            value = round(comp['base'] * multiplier * (1 + variation), 1)
            cost = round(value * 1.5, 1)
            change = round(variation * 100, 1)
            ConsumptionReading.objects.create(
                equipment_name=equipment_name,
                component_name=comp['name'],
                component_id=comp['id'],
                period=period,
                date=date,
                consumption_kwh=value,
                cost_sar=cost,
                change_percent=change,
            )

        for equipment in equipments:
            # فترة "يوم": سجل لكل يوم من آخر 7 أيام (يغذي الرسم البياني)
            for day_offset in range(6, -1, -1):
                reading_date = today - timedelta(days=day_offset)
                for comp in equipment['components']:
                    make_reading(equipment['name'], comp, 'day', reading_date, 1)
                    created_count += 1

            # فترة "أسبوع": سجل واحد لكل مكوّن، بقيمة تقريبية لمجموع الأسبوع
            for comp in equipment['components']:
                make_reading(equipment['name'], comp, 'week', today, 7)
                created_count += 1

            # فترة "شهر": سجل واحد لكل مكوّن، بقيمة تقريبية لمجموع الشهر
            for comp in equipment['components']:
                make_reading(equipment['name'], comp, 'month', today, 30)
                created_count += 1

        self.stdout.write(self.style.SUCCESS(f'تم إنشاء {created_count} سجل بنجاح.'))