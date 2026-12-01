from django.contrib import admin
from .models import Factory, ProductionLine, Equipment, Sensor, Alert

@admin.register(Factory)
class FactoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'location', 'created_at')
    search_fields = ('name', 'location')

@admin.register(ProductionLine)
class ProductionLineAdmin(admin.ModelAdmin):
    list_display = ('name', 'factory', 'location', 'created_at')
    list_filter = ('factory',)
    search_fields = ('name',)

@admin.register(Equipment)
class EquipmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'code','factory', 'production_line', 'power_kw')
    list_filter = ('factory', 'production_line__factory', 'equipment_type')
    search_fields = ('name', 'code')

@admin.register(Sensor)
class SensorAdmin(admin.ModelAdmin):
    list_display = ('name', 'equipment', 'signal_type', 'unit')
    list_filter = ('signal_type', 'measurement_type')

@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ('source', 'alert_type', 'severity', 'is_resolved', 'is_read', 'created_at')
    list_filter = ('severity', 'is_resolved', 'is_read', 'alert_type')
