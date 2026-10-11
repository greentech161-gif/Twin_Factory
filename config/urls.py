from django.contrib import admin
from django.urls import path, include

from django.urls import include, path

urlpatterns = [
<<<<<<< HEAD
    path('admin/', admin.site.urls),
    path('consumption/', include('consumption.urls')),
=======
    path("accounts/", include("accounts.urls")),
>>>>>>> 605b365 (Login pages)
]