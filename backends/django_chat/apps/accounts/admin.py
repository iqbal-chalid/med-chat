from django.contrib import admin

from .models import Account, AuthIdentity


@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = ("id", "created_at", "updated_at")
    readonly_fields = ("id", "created_at", "updated_at")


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
    readonly_fields = ("created_at",)
