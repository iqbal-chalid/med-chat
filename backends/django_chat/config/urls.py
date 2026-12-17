from django.contrib import admin
from django.urls import path, include

from .views import hello_api

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/hello/", hello_api),
    path("api/", include("apps.chat.urls")),
    path("api/auth/", include("apps.accounts.urls")),
    path("api/configuration/", include("apps.configuration.urls")),
    path("api/healthcare/", include("apps.healthcare.urls")),
]
