from django.urls import path

from .views import (
    AdminLoginView,
    AdminMetadataView,
    AdminModelListView,
    AdminModelDetailView,
    CustomFormSubmitView,
)

urlpatterns = [
    path("auth/login/", AdminLoginView.as_view(), name="admin-login"),
    path("metadata/", AdminMetadataView.as_view(), name="metadata"),
    path("models/<str:app_label>/<str:model_name>/", AdminModelListView.as_view(), name="model-list"),
    path("models/<str:app_label>/<str:model_name>/<str:pk>/", AdminModelDetailView.as_view(), name="model-detail"),
    path("forms/<str:form_name>/submit/", CustomFormSubmitView.as_view(), name="custom-form-submit"),
]
