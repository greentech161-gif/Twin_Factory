from django.contrib import admin

from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("action", "user_name", "source", "created_at")
    list_filter = ("source",)
    search_fields = ("action", "user_name")
    readonly_fields = ("user", "user_name", "action", "source", "created_at")