from django.urls import path

from .views import LoginView, AccountTokenRefreshView

urlpatterns = [
    path("login/", LoginView.as_view(), name="login"),
    path("refresh/", AccountTokenRefreshView.as_view(), name="token-refresh"),
]
