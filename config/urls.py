from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('billing/', include('billing.urls')),
    path('consumption/', include('consumption.urls')),
    path("accounts/", include("accounts.urls")),
    path('super_admin/audit/', include('audit.urls')),
    path('complaints/', include('complaints.urls')),
    path('', include('home.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)