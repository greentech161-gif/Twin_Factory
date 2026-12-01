from django.contrib import admin

from .models import Complaint


@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "equipment", "priority", "status", "created_at")
    list_filter = ("status", "priority")
    search_fields = ("title", "description", "user__username")