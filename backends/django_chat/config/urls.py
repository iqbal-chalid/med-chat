from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

from .views import hello_api

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/hello/", hello_api),
    path("api/", include("apps.chat.urls")),
    path("api/auth/", include("apps.accounts.urls")),
    path("api/configuration/", include("apps.configuration.urls")),
    path("api/healthcare/", include("apps.healthcare.urls")),
    path("api/admin/", include("web_admin_api.api.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
