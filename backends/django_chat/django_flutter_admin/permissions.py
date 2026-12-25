from rest_framework.permissions import BasePermission
from apps.accounts.models import AuthIdentity
from django.contrib.auth import get_user_model


class DjangoStaffPermission(BasePermission):
    """Map the authenticated MedChat Account to its linked Django staff user."""
    message = "A linked active Django staff account is required."

    def has_permission(self, request, view):
        account = request.user
        if not getattr(account, "is_authenticated", False):
            return False
        identity = AuthIdentity.objects.filter(account=account, provider="django").first()
        if not identity:
            return False
        User = get_user_model()
        try:
            user = User.objects.filter(pk=identity.provider_user_id, is_active=True, is_staff=True).first()
        except (ValueError, TypeError):
            return False
        if not user:
            return False
        request.admin_user = user
        return True
