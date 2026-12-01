from django.urls import path

from . import views

app_name = "complaints"

urlpatterns = [
    # مسارات عامل المصنع
    path("", views.my_complaints, name="my_complaints"),
    path("new/", views.submit_complaint, name="submit"),
    path("<int:pk>/", views.complaint_detail, name="detail"),

    # مسارات مدير المصنع (إدارة ومراجعة الشكاوي)
    path("manage/", views.manager_complaints, name="manager_list"),
    path("manage/<int:pk>/", views.manager_complaint_detail, name="manager_detail"),
    path("manage/<int:pk>/status/", views.update_complaint_status, name="update_status"),
]