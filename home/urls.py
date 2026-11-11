from django.urls import path

from home import report_view, services_view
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
   path('super_admin/', views.super_admin, name='super_admin'),
   path('realtime_data/', views.realtime_data, name='realtime_data'),
   
]