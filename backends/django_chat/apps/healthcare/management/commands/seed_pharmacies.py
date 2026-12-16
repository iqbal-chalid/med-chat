from django.core.management.base import BaseCommand
from django.db import transaction

from apps.configuration.models import AppSetting


# These are fictional development fixtures, not verified real pharmacies.
DEMO_PHARMACIES = [
    {
        "name": "Demo Apotek Harmoni",
        "address": "Jl. Merdeka No. 10, Tangerang, Banten",
        "phone": "021-555-0101",
        "is_active": True,
        "weekly_hours": {
            "0": {"opens_at": "08:00", "closes_at": "21:00"},
            "1": {"opens_at": "08:00", "closes_at": "21:00"},
            "2": {"opens_at": "08:00", "closes_at": "21:00"},
            "3": {"opens_at": "08:00", "closes_at": "21:00"},
            "4": {"opens_at": "08:00", "closes_at": "21:00"},
            "5": {"opens_at": "08:00", "closes_at": "18:00"},
            "6": {"is_closed": True},
        },
    },
    {
        "name": "Demo Apotek Sehat Sentosa",
        "address": "Jl. Gatot Subroto No. 22, Tangerang, Banten",
        "phone": "021-555-0102",
        "is_active": True,
        "weekly_hours": {
            "0": {"opens_at": "07:00", "closes_at": "23:00"},
            "1": {"opens_at": "07:00", "closes_at": "23:00"},
            "2": {"opens_at": "07:00", "closes_at": "23:00"},
            "3": {"opens_at": "07:00", "closes_at": "23:00"},
            "4": {"opens_at": "07:00", "closes_at": "23:00"},
            "5": {"opens_at": "07:00", "closes_at": "23:00"},
            "6": {"opens_at": "09:00", "closes_at": "17:00"},
        },
    },
    {
        "name": "Demo Apotek 24 Jam Cibodas",
        "address": "Jl. Raya Cibodas No. 5, Tangerang, Banten",
        "phone": "021-555-0103",
        "is_active": True,
        "weekly_hours": {
            str(day): {"opens_at": "00:00", "closes_at": "23:59"}
            for day in range(7)
        },
    },
]


class Command(BaseCommand):
    help = "Seed fictional demo pharmacies and their weekly opening hours."

    @transaction.atomic
    def handle(self, *args, **options):
        setting, created = AppSetting.objects.update_or_create(
            key="pharmacy_directory",
            defaults={
                "value": {"pharmacies": DEMO_PHARMACIES},
                "category": "healthcare",
                "description": (
                    "Fictional development-only pharmacy directory and weekly hours. "
                    "Replace with verified operational data before production."
                ),
                "is_active": True,
            },
        )
        action = "created" if created else "updated"
        self.stdout.write(self.style.SUCCESS(
            f"Pharmacy directory {action}: {len(DEMO_PHARMACIES)} demo pharmacies."
        ))
        self.stdout.write(self.style.WARNING(
            "WARNING: All seeded pharmacy names, addresses, phone numbers, and hours "
            "are fictional development data. Do not use as real-world information."
        ))
