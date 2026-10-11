import random
from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from consumption.models import ConsumptionReading


class Command(BaseCommand):
    help = 'يولّد بيانات استهلاك تجريبية لآخر 7 أيام'

    def handle(self, *args, **options):
        components = [
            {'name': 'موتور رئيسي', 'id': 'MTR-01', 'base': 412},
            {'name': 'سخان تسخين', 'id': 'HTR-01', 'base': 295},
            {'name': 'مروحة التبريد', 'id': 'FAN-01', 'base': 63},
            {'name': 'بلية رقم 37', 'id': 'BRG-37', 'base': 58},
        ]

        equipment_name = 'درفلة صلب رقم 1'
        today = timezone.now().date()

        created_count = 0
        for day_offset in range(6, -1, -1):  # من قبل 6 أيام لين اليوم
            reading_date = today - timedelta(days=day_offset)

            for comp in components:
                # نولّد قيمة قريبة من الأساس مع اختلاف بسيط عشوائي
                variation = random.uniform(-0.15, 0.15)
                value = round(comp['base'] * (1 + variation), 1)
                cost = round(value * 1.5, 1)
                change = round(variation * 100, 1)

                ConsumptionReading.objects.create(
                    equipment_name=equipment_name,
                    component_name=comp['name'],
                    component_id=comp['id'],
                    period='day',
                    date=reading_date,
                    consumption_kwh=value,
                    cost_sar=cost,
                    change_percent=change,
                )
                created_count += 1

        self.stdout.write(self.style.SUCCESS(f'تم إنشاء {created_count} سجل بنجاح.'))