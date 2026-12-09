from django.urls import path

from .views import AppConfigurationView

urlpatterns = [
    path(
        "",
        AppConfigurationView.as_view(),
        name="app-configuration",
    ),
]
