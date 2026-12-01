from django.urls import path
from . import views

app_name = "billing"

urlpatterns = [
    path("", views.invoice_page, name="invoice"),
    path("pdf/", views.invoice_pdf, name="invoice_pdf"),
]
