import re
from datetime import date, datetime, timedelta

from django.utils import timezone


class EntityExtractor:
    """Extract deterministic entities from Indonesian and English messages."""

    SPECIALTY_ALIASES = {
        "General Practice": (
            "general practice",
            "general practitioner",
            "general doctor",
            "gp",
            "dokter umum",
        ),
        "Cardiology": (
            "cardiology",
            "cardiologist",
            "jantung",
            "dokter jantung",
        ),
        "Internal Medicine": (
            "internal medicine",
            "internist",
            "penyakit dalam",
            "dokter penyakit dalam",
        ),
        "Pediatrics": (
            "pediatrics",
            "pediatrician",
            "paediatrics",
            "paediatrician",
            "pedetrician",
            "pedriatician",
            "anak",
            "dokter anak",
        ),
        "Obstetrics and Gynecology": (
            "obstetrics and gynecology",
            "obstetrics",
            "gynecology",
            "gynaecology",
            "obgyn",
            "kandungan",
            "kebidanan",
        ),
        "Neurology": (
            "neurology",
            "neurologist",
            "saraf",
            "dokter saraf",
        ),
        "General Surgery": (
            "general surgery",
            "surgeon",
            "bedah umum",
            "dokter bedah",
        ),
        "Dermatology": (
            "dermatology",
            "dermatologist",
            "kulit",
            "dokter kulit",
        ),
    }

    TIME_PERIOD_ALIASES = {
        "MORNING": (
            "morning",
            "in the morning",
            "pagi",
            "pagi hari",
        ),
        "AFTERNOON": (
            "afternoon",
            "in the afternoon",
            "siang",
            "siang hari",
            "sore",
            "sore hari",
        ),
        "EVENING": (
            "evening",
            "in the evening",
            "malam",
            "malam hari",
            "night",
            "at night",
        ),
    }

    WEEKDAYS = {
        "monday": 0,
        "senin": 0,
        "tuesday": 1,
        "selasa": 1,
        "wednesday": 2,
        "rabu": 2,
        "thursday": 3,
        "kamis": 3,
        "friday": 4,
        "jumat": 4,
        "jum'at": 4,
        "saturday": 5,
        "sabtu": 5,
        "sunday": 6,
        "minggu": 6,
    }

    def __init__(self, today_provider=None):
        """
        Args:
            today_provider:
                Optional callable returning today's date.
                Useful for deterministic testing.
        """
        self.today_provider = today_provider or timezone.localdate

    def extract(self, message: str) -> dict:
        """Extract supported entities from a message."""

        if not isinstance(message, str):
            return self._empty_result()

        normalized = message.strip().lower()

        specialty = self.extract_specialty(normalized)
        date_range = self.extract_date_range(normalized)
        requested_date = None if date_range else self.extract_date(normalized)
        return {
            "specialty": specialty,
            "specialty_label": self.extract_specialty_label(normalized, specialty),
            "date": requested_date,
            "date_range": date_range,
            "time_period": self.extract_time_period(normalized),
            "facility_id": self.extract_facility_id(normalized),
        }

    @staticmethod
    def _empty_result() -> dict:
        return {
            "specialty": None,
            "specialty_label": None,
            "date": None,
            "date_range": None,
            "time_period": None,
            "facility_id": None,
        }

    def extract_specialty(self, message: str) -> str | None:
        """Return a standardized specialty name."""

        candidates = []

        for specialty, aliases in self.SPECIALTY_ALIASES.items():
            for alias in aliases:
                pattern = r"(?<!\w)" + re.escape(alias) + r"(?!\w)"

                if re.search(pattern, message):
                    candidates.append((len(alias), specialty))

        if not candidates:
            return None

        # Prefer the longest matching alias to avoid ambiguous short terms.
        candidates.sort(reverse=True)

        return candidates[0][1]

    def extract_specialty_label(
        self,
        message: str,
        specialty: str | None = None,
    ) -> str | None:
        """Return the user's Indonesian specialty wording for display.

        The canonical ``specialty`` remains the value used by healthcare
        queries. This separate label prevents internal English identifiers
        such as ``Cardiology`` leaking into Indonesian responses.
        """
        if not specialty:
            return None

        indonesian_labels = {
            "General Practice": "dokter umum",
            "Cardiology": "dokter jantung",
            "Internal Medicine": "dokter penyakit dalam",
            "Pediatrics": "dokter anak",
            "Obstetrics and Gynecology": "dokter kandungan",
            "Neurology": "dokter saraf",
            "General Surgery": "dokter bedah",
            "Dermatology": "dokter kulit",
        }
        aliases = self.SPECIALTY_ALIASES.get(specialty, ())
        indonesian_aliases = tuple(
            alias for alias in aliases
            if alias.startswith("dokter ")
            or alias in {
                "jantung", "anak", "kulit", "saraf", "kandungan",
                "kebidanan", "penyakit dalam", "bedah umum",
            }
        )
        if any(
            re.search(r"(?<!\w)" + re.escape(alias) + r"(?!\w)", message)
            for alias in indonesian_aliases
        ):
            return indonesian_labels.get(specialty)
        return None

    def extract_time_period(self, message: str) -> str | None:
        """Extract a normalized time period."""

        candidates = []

        for period, aliases in self.TIME_PERIOD_ALIASES.items():
            for alias in aliases:
                pattern = r"(?<!\w)" + re.escape(alias) + r"(?!\w)"

                if re.search(pattern, message):
                    candidates.append((len(alias), period))

        if not candidates:
            return None

        candidates.sort(reverse=True)

        return candidates[0][1]

    def extract_date_range(self, message: str) -> dict | None:
        """Extract calendar-month or calendar-week ranges."""
        today = self.today_provider()
        if not isinstance(today, date):
            raise TypeError("today_provider must return a date.")

        normalized = " ".join((message or "").lower().split())

        # Month ranges must be checked before week ranges. In particular,
        # "bulan depan" means the next calendar month, not a relative week.
        next_month = re.search(r"\bbulan\s+depan\b|\bnext\s+month\b", normalized)
        this_month = re.search(r"\bbulan\s+ini\b|\bthis\s+month\b", normalized)
        if next_month or this_month:
            if next_month:
                if today.month == 12:
                    start = date(today.year + 1, 1, 1)
                else:
                    start = date(today.year, today.month + 1, 1)
                label = "bulan depan" if "bulan" in normalized else "next month"
            else:
                start = date(today.year, today.month, 1)
                label = "bulan ini" if "bulan" in normalized else "this month"
            following_month = (start.replace(day=28) + timedelta(days=4)).replace(day=1)
            end = following_month - timedelta(days=1)
            return {
                "start_date": start.isoformat(),
                "end_date": end.isoformat(),
                "label": label,
            }

        next_week = re.search(r"\b(?:minggu|pekan)\s+depan\b|\bnext\s+week\b", normalized)
        this_week = re.search(r"\b(?:minggu|pekan)\s+ini\b|\bthis\s+week\b", normalized)
        if not next_week and not this_week:
            return None

        has_named_weekday = any(
            re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", normalized)
            for name in self.WEEKDAYS
            if name != "minggu"
        )
        if has_named_weekday:
            return None

        this_monday = today - timedelta(days=today.weekday())
        start = this_monday + timedelta(days=7) if next_week else this_monday
        end = start + timedelta(days=6)
        return {
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
            "label": "minggu depan" if next_week else "minggu ini",
        }

    def extract_date(self, message: str) -> str | None:
        """Extract a date and return it in YYYY-MM-DD format."""

        today = self.today_provider()
        message = " ".join((message or "").lower().split())

        if not isinstance(today, date):
            raise TypeError("today_provider must return a date.")

        # Relative dates.
        relative_dates = {
            "today": 0,
            "hari ini": 0,
            "tomorrow": 1,
            "besok": 1,
            "esok": 1,
            "day after tomorrow": 2,
            "lusa": 2,
        }

        for phrase, offset in sorted(
            relative_dates.items(),
            key=lambda item: len(item[0]),
            reverse=True,
        ):
            if re.search(
                r"(?<!\w)" + re.escape(phrase) + r"(?!\w)",
                message,
            ):
                return (today + timedelta(days=offset)).isoformat()

        # Explicit ISO date: YYYY-MM-DD.
        iso_match = re.search(
            r"(?<!\d)(\d{4}-\d{2}-\d{2})(?!\d)",
            message,
        )

        if iso_match:
            return self._validate_date(
                iso_match.group(1),
                "%Y-%m-%d",
            )

        # Explicit date: DD/MM/YYYY or DD-MM-YYYY.
        numeric_match = re.search(
            r"(?<!\d)(\d{1,2})[/\-](\d{1,2})[/\-](\d{4})(?!\d)",
            message,
        )

        if numeric_match:
            day, month, year = numeric_match.groups()

            try:
                return date(
                    int(year),
                    int(month),
                    int(day),
                ).isoformat()
            except ValueError:
                return None

        # "Minggu depan" / "pekan depan" without a named weekday
        # refers to a week range, not a specific date.
        has_next_week_phrase = re.search(
            r"\b(?:minggu|pekan)\s+depan\b",
            message,
        )

        has_explicit_weekday = any(
            re.search(
                r"(?<!\w)" + re.escape(weekday_name) + r"(?!\w)",
                message,
            )
            for weekday_name in self.WEEKDAYS
            if weekday_name != "minggu"
        )

        if has_next_week_phrase and not has_explicit_weekday:
            return None

        # Weekday expressions.
        return self._extract_weekday(message, today)

    def _extract_weekday(
        self,
        message: str,
        today: date,
    ) -> str | None:
        for weekday_name, weekday_number in self.WEEKDAYS.items():
            pattern = r"(?<!\w)" + re.escape(weekday_name) + r"(?!\w)"

            if not re.search(pattern, message):
                continue

            days_ahead = (weekday_number - today.weekday()) % 7

            next_week_patterns = (
                rf"\bnext\s+{re.escape(weekday_name)}\b",
                rf"\bminggu\s+depan\s+{re.escape(weekday_name)}\b",
                rf"\bpekan\s+depan\s+{re.escape(weekday_name)}\b",
            )

            is_next_week = any(
                re.search(pattern, message) for pattern in next_week_patterns
            )

            if days_ahead == 0 and not is_next_week:
                return today.isoformat()

            if is_next_week:
                days_ahead += 7

            return (today + timedelta(days=days_ahead)).isoformat()

        return None

    @staticmethod
    def _validate_date(
        value: str,
        date_format: str,
    ) -> str | None:
        try:
            return (
                datetime.strptime(
                    value,
                    date_format,
                )
                .date()
                .isoformat()
            )
        except ValueError:
            return None

    @staticmethod
    def extract_facility_id(message: str) -> int | None:
        """Extract a facility ID only when explicitly provided."""

        patterns = (
            r"\bfacility\s*(?:id)?\s*[:#]?\s*(\d+)\b",
            r"\bfasilitas\s*(?:id)?\s*[:#]?\s*(\d+)\b",
            r"\bclinic\s*(?:id)?\s*[:#]?\s*(\d+)\b",
            r"\bhospital\s*(?:id)?\s*[:#]?\s*(\d+)\b",
        )

        for pattern in patterns:
            match = re.search(pattern, message)

            if match:
                return int(match.group(1))

        return None
