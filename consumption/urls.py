from django.urls import path
from . import views

urlpatterns = [
    path('', views.consumption_page, name='consumption_page'),
]