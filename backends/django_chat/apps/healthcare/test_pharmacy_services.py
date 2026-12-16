from datetime import date

from django.test import TestCase

from apps.configuration.models import AppSetting
from apps.healthcare.pharmacy_services import get_pharmacy_hours


class PharmacyHoursServiceTests(TestCase):
    def test_returns_different_hours_for_multiple_pharmacies(self):
        AppSetting.objects.create(
            key="pharmacy_directory",
            category="healthcare",
            value={
                "pharmacies": [
                    {
                        "name": "Pharmacy A",
                        "weekly_hours": {"6": {"is_closed": True}},
                    },
                    {
                        "name": "Pharmacy B",
                        "weekly_hours": {
                            "6": {"opens_at": "09:00", "closes_at": "17:00"}
                        },
                    },
                ]
            },
        )

        result = get_pharmacy_hours(date(2026, 12, 20))

        self.assertEqual(len(result), 2)
        self.assertTrue(result[0]["is_closed"])
        self.assertEqual(result[1]["opens_at"], "09:00")
        self.assertEqual(result[1]["closes_at"], "17:00")

    def test_inactive_pharmacy_is_not_returned(self):
        AppSetting.objects.create(
            key="pharmacy_directory",
            category="healthcare",
            value={"pharmacies": [{"name": "Inactive Pharmacy", "is_active": False}]},
        )
        self.assertEqual(get_pharmacy_hours(date(2026, 12, 20)), [])
