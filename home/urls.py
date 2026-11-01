from django.urls import path
from . import views
app_name = 'home'
urlpatterns = [
   path('', views.landing, name='landing'),
   path('dashboard/', views.dashboard, name='dashboard'),
   path('lines/add/', views.add_line, name='add_line'),
   path('equipment/add/', views.add_equipment, name='add_equipment'),
   path('equipment/', views.equipment_list, name='equipment_list'),
]