from django.shortcuts import render
from django.utils import timezone
from datetime import timedelta
from .models import ConsumptionReading


def consumption_page(request, equipment_name):
    period = request.GET.get('period', 'week')

    readings = ConsumptionReading.objects.filter(
        period=period, equipment_name=equipment_name
    )

    total_kwh = sum(r.consumption_kwh for r in readings)
    total_cost = sum(r.cost_sar for r in readings)
    count = readings.count()
    avg_kwh = total_kwh / count if count > 0 else 0
    top_reading = readings.order_by('-consumption_kwh').first()

    readings_with_percent = []
    for r in readings:
        percent = (r.consumption_kwh / total_kwh * 100) if total_kwh > 0 else 0
        readings_with_percent.append({'reading': r, 'percent': round(percent, 1)})

    today = timezone.now().date()
    day_names = ['الاثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة', 'السبت', 'الأحد']
    trend_labels = []
    trend_values = []
    for day_offset in range(6, -1, -1):
        day = today - timedelta(days=day_offset)
        day_total = sum(
            r.consumption_kwh for r in ConsumptionReading.objects.filter(
                period='day', date=day, equipment_name=equipment_name
            )
        )
        trend_labels.append(day_names[day.weekday()])
        trend_values.append(round(day_total, 1))

    context = {
        'equipment_name': equipment_name,
        'readings_with_percent': readings_with_percent,
        'total_kwh': round(total_kwh, 1),
        'total_cost': round(total_cost, 1),
        'avg_kwh': round(avg_kwh, 1),
        'top_reading': top_reading,
        'current_period': period,
        'trend_labels': trend_labels,
        'trend_values': trend_values,
    }
    return render(request, 'consumption/consumption.html', context)


def equipment_list(request):
    equipment_names = (
        ConsumptionReading.objects.values_list('equipment_name', flat=True)
        .distinct()
        .order_by('equipment_name')
    )
    return render(request, 'consumption/equipment_list.html', {
        'equipment_names': equipment_names,
    })


def component_detail(request, equipment_name, component_id):
    today = timezone.now().date()
    day_names = ['الاثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة', 'السبت', 'الأحد']

    daily_readings = ConsumptionReading.objects.filter(
        equipment_name=equipment_name,
        component_id=component_id,
        period='day',
    ).order_by('date')

    trend_labels = []
    trend_values = []
    for day_offset in range(6, -1, -1):
        day = today - timedelta(days=day_offset)
        reading = daily_readings.filter(date=day).first()
        trend_labels.append(day_names[day.weekday()])
        trend_values.append(reading.consumption_kwh if reading else 0)

    latest = daily_readings.order_by('-date').first()
    week_total = sum(r.consumption_kwh for r in daily_readings)

    context = {
        'equipment_name': equipment_name,
        'component_id': component_id,
        'component_name': latest.component_name if latest else component_id,
        'latest': latest,
        'week_total': round(week_total, 1),
        'trend_labels': trend_labels,
        'trend_values': trend_values,
    }
    return render(request, 'consumption/component_detail.html', context)