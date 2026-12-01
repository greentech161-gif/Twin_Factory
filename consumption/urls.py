from django.urls import path
from . import views

app_name = 'consumption'

urlpatterns = [
    path('', views.company_list, name='company_list'),
    path('<str:company_name>/', views.equipment_list, name='equipment_list'),
    path('<str:company_name>/<str:equipment_name>/', views.consumption_page, name='consumption_page'),
    path('<str:company_name>/<str:equipment_name>/<str:component_id>/', views.component_detail, name='component_detail'),
]