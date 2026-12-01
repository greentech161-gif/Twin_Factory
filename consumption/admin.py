from django.contrib import admin
from .models import ConsumptionReading


@admin.register(ConsumptionReading)
class ConsumptionReadingAdmin(admin.ModelAdmin):
    list_display = ('component_name', 'equipment_name', 'period', 'date', 'consumption_kwh', 'cost_sar', 'change_percent')
    list_filter = ('period', 'equipment_name')
    search_fields = ('component_name', 'component_id', 'equipment_name')
