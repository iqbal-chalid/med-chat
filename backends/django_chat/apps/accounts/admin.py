from django.contrib import admin
from django.contrib.auth import get_user_model
from django.utils.formats import date_format
from django.utils.html import format_html

from .models import Account, AuthIdentity


@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "full_name",
        "account_label",
        "user_details",
        "email",
    )

    list_display_links = ("id", "account_label")

    search_fields = (
        "id",
        "full_name",
        "auth_identities__provider_user_id",
    )

    readonly_fields = (
        "id",
        "created_at",
        "updated_at",
    )

    ordering = ("-created_at",)

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        return queryset.prefetch_related("auth_identities")

    def get_linked_user(self, obj):
        if not hasattr(obj, "_admin_linked_user"):

            identity = next(
                (
                    item
                    for item in obj.auth_identities.all()
                    if item.provider == "django"
                ),
                None,
            )

            user = None

            if identity:
                User = get_user_model()

                try:
                    user = User.objects.filter(pk=identity.provider_user_id).first()
                except (ValueError, TypeError):
                    user = None

            obj._admin_linked_user = user

        return obj._admin_linked_user

    @admin.display(description="Account")
    def account_label(self, obj):
        user = self.get_linked_user(obj)

        if not user:
            return "Unlinked account"

        name = user.get_full_name().strip()

        if not name:
            name = user.username or user.email

        if name:
            return f"{name}'s account"

        return "Account"

    @admin.display(description="User")
    def user_details(self, obj):
        user = self.get_linked_user(obj)

        username = user.get_username() if user else "Unlinked account"

        return format_html(
            '<div style="font-size: inherit; '
            'font-weight: normal; margin-bottom: 8px;">'
            "{}</div>"
            '<div style="font-size: 12px; line-height: 1.8;">'
            '<div><span style="color: #6b7280;">Created:</span> '
            "{}</div>"
            '<div><span style="color: #6b7280;">Updated:</span> '
            "{}</div>"
            "</div>",
            username,
            date_format(obj.created_at, "DATETIME_FORMAT"),
            date_format(obj.updated_at, "DATETIME_FORMAT"),
        )

    @admin.display(description="Email")
    def email(self, obj):
        user = self.get_linked_user(obj)

        if user:
            return getattr(user, "email", "") or "-"

        return "-"


@admin.register(AuthIdentity)
class AuthIdentityAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "account",
        "provider",
        "provider_user_id",
        "created_at",
    )

    list_filter = ("provider",)

    search_fields = (
        "provider_user_id",
        "account__id",
    )

    readonly_fields = ("created_at",)
