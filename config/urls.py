from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('billing/', include('billing.urls')),
    path('consumption/', include('consumption.urls')),
    path("accounts/", include("accounts.urls")),
     path('', include('home.urls')),
]
