"""Configuration-backed pharmacy directory and weekly opening-hours lookup."""

from datetime import date

from apps.configuration.models import AppSetting

PHARMACY_DIRECTORY_KEY = "pharmacy_directory"


def get_pharmacy_hours(requested_date: date, pharmacy_name: str | None = None) -> list[dict]:
    """Return active pharmacy records and the hours for ``requested_date``.

    Data is stored in AppSetting so the first pharmacy MVP needs no schema
    migration. Missing or malformed configuration safely returns an empty list.
    """
    setting = AppSetting.objects.filter(
        key=PHARMACY_DIRECTORY_KEY,
        is_active=True,
    ).first()
    if not setting or not isinstance(setting.value, dict):
        return []

    pharmacies = setting.value.get("pharmacies", [])
    if not isinstance(pharmacies, list):
        return []

    normalized_name = (pharmacy_name or "").strip().casefold()
    results = []
    for pharmacy in pharmacies:
        if not isinstance(pharmacy, dict) or not pharmacy.get("is_active", True):
            continue
        name = str(pharmacy.get("name", "")).strip()
        if not name:
            continue
        if normalized_name and normalized_name not in name.casefold():
            continue

        weekly_hours = pharmacy.get("weekly_hours", {})
        day_hours = weekly_hours.get(str(requested_date.weekday()), {})
        if not isinstance(day_hours, dict):
            day_hours = {}

        results.append({
            "name": name,
            "address": pharmacy.get("address", ""),
            "phone": pharmacy.get("phone", ""),
            "is_closed": bool(day_hours.get("is_closed", False)),
            "opens_at": day_hours.get("opens_at"),
            "closes_at": day_hours.get("closes_at"),
        })

    return results
