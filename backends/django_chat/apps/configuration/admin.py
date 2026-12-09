from django.contrib import admin

from .models import AppSetting, LocalizedContent


@admin.register(AppSetting)
class AppSettingAdmin(admin.ModelAdmin):
    list_display = (
        "key",
        "category",
        "is_active",
        "updated_at",
    )
    list_filter = (
        "category",
        "is_active",
    )
    search_fields = (
        "key",
        "description",
    )
    readonly_fields = (
        "created_at",
        "updated_at",
    )
    ordering = (
        "category",
        "key",
    )


@admin.register(LocalizedContent)
class LocalizedContentAdmin(admin.ModelAdmin):
    list_display = (
        "key",
        "language_code",
        "is_active",
        "updated_at",
    )
    list_filter = (
        "language_code",
        "is_active",
    )
    search_fields = (
        "key",
        "content",
        "description",
    )
    readonly_fields = (
        "created_at",
        "updated_at",
    )
    ordering = (
        "key",
        "language_code",
    )
