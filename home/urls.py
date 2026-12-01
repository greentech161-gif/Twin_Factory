from django.urls import path

from home import report_view, services_view, alerts_views, admin_views
from . import views
app_name = 'home'
urlpatterns = [
   path('', views.landing, name='landing'),
   path('dashboard/', views.dashboard, name='dashboard'),
   path('lines/add/', views.add_line, name='add_line'),
   path('equipment/add/', views.add_equipment, name='add_equipment'),
   path('equipment/', views.equipment_list, name='equipment_list'),
   path("equipment/<int:pk>/report/", report_view.equipment_report_pdf, name="equipment_report"),
   path("services/", services_view.services, name="services"),
   path('ai_assistant/', views.ai_assistant, name='ai_assistant'),
   path('factory/add/', views.add_factory, name='add_factory'),
   path('super_admin/', admin_views.super_admin, name='super_admin'),
   path('super_admin/users/<int:pk>/toggle/', admin_views.toggle_user_active, name='toggle_user_active'),
   path('realtime_data/', views.realtime_data, name='realtime_data'),
   path('realtime_data/api/status/', views.realtime_status_api, name='realtime_status_api'),
   path('api/readings/', views.ingest_readings, name='ingest_readings'),
   path('factory/<int:pk>/edit/', views.edit_factory, name='edit_factory'),
   path('lines/<int:pk>/edit/', views.edit_line, name='edit_line'),
   path('equipment/<int:pk>/edit/', views.edit_equipment, name='edit_equipment'),
   path('factory/<int:pk>/delete/', views.delete_factory, name='delete_factory'),
   path('lines/<int:pk>/delete/', views.delete_line, name='delete_line'),
   path('equipment/<int:pk>/delete/', views.delete_equipment, name='delete_equipment'),
   path("realtime-data/manual-reading/", views.submit_manual_reading, name="submit_manual_reading"),
   # التنبيهات
   path('alerts/', alerts_views.alerts_page, name='alerts'),
   path('alerts/api/', alerts_views.alerts_api, name='alerts_api'),
   path('alerts/api/count/', alerts_views.alerts_count_api, name='alerts_count_api'),
   path('alerts/api/read-all/', alerts_views.alert_mark_all_read, name='alert_mark_all_read'),
   path('alerts/api/<int:pk>/read/', alerts_views.alert_mark_read, name='alert_mark_read'),
   path('alerts/api/<int:pk>/delete/', alerts_views.alert_delete, name='alert_delete'),
]