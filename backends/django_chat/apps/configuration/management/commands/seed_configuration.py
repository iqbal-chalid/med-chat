from django.core.management.base import BaseCommand
from django.db import transaction

from apps.configuration.models import AppSetting, LocalizedContent


class Command(BaseCommand):
    help = "Seed initial MedChat application configuration."

    APP_SETTINGS = [
        {
            "key": "primary_color",
            "value": "#2563EB",
            "category": "appearance",
            "description": "Primary application brand color.",
        },
        {
            "key": "secondary_color",
            "value": "#64748B",
            "category": "appearance",
            "description": "Secondary application brand color.",
        },
        {
            "key": "theme_mode",
            "value": "system",
            "category": "appearance",
            "description": "Default application theme mode.",
        },
        {
            "key": "maintenance_mode",
            "value": False,
            "category": "general",
            "description": "Indicates whether maintenance mode is enabled.",
        },
        {
            "key": "application_name",
            "value": "MedChat",
            "category": "general",
            "description": "Application display name.",
        },
    ]

    LOCALIZED_CONTENTS = [
        {
            "key": "welcome_message",
            "language_code": "id",
            "content": (
                "Selamat datang kembali! " "Ada yang bisa saya bantu hari ini?"
            ),
            "description": "Welcome message displayed after login.",
        },
        {
            "key": "welcome_message",
            "language_code": "en",
            "content": ("Welcome back! " "How can I help you today?"),
            "description": "Welcome message displayed after login.",
        },
    ]

    @transaction.atomic
    def handle(self, *args, **options):
        settings_created = 0
        settings_updated = 0
        contents_created = 0
        contents_updated = 0

        self.stdout.write("Seeding application settings...")

        for item in self.APP_SETTINGS:
            _, created = AppSetting.objects.update_or_create(
                key=item["key"],
                defaults={
                    "value": item["value"],
                    "category": item["category"],
                    "description": item["description"],
                    "is_active": True,
                },
            )

            if created:
                settings_created += 1
            else:
                settings_updated += 1

        self.stdout.write("Seeding localized contents...")

        for item in self.LOCALIZED_CONTENTS:
            _, created = LocalizedContent.objects.update_or_create(
                key=item["key"],
                language_code=item["language_code"],
                defaults={
                    "content": item["content"],
                    "description": item["description"],
                    "is_active": True,
                },
            )

            if created:
                contents_created += 1
            else:
                contents_updated += 1

        self.stdout.write("")
        self.stdout.write(
            self.style.SUCCESS("Configuration seeding completed successfully!")
        )

        self.stdout.write(
            f"App settings: {settings_created} created, " f"{settings_updated} updated."
        )

        self.stdout.write(
            f"Localized contents: {contents_created} created, "
            f"{contents_updated} updated."
        )
