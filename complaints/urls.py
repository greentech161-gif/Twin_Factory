from django.urls import path

from . import views

app_name = "complaints"

urlpatterns = [
    path("", views.my_complaints, name="my_complaints"),
    path("new/", views.submit_complaint, name="submit"),
    path("<int:pk>/", views.complaint_detail, name="detail"),
]