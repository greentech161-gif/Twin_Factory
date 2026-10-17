from django.urls import path
from . import views

app_name = 'consumption'

urlpatterns = [
    path('', views.equipment_list, name='equipment_list'),
    path('<str:equipment_name>/', views.consumption_page, name='consumption_page'),
    path('<str:equipment_name>/<str:component_id>/', views.component_detail, name='component_detail'),
]