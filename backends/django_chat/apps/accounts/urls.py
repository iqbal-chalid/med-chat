from django.urls import path

from .views import LoginView, AccountProfileView, AccountTokenRefreshView

urlpatterns = [
    path("login/", LoginView.as_view(), name="login"),
    path("profile/", AccountProfileView.as_view(), name="account-profile"),
    path("refresh/", AccountTokenRefreshView.as_view(), name="token-refresh"),
]
