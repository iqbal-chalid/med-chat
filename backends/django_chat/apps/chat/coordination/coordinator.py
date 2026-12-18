from datetime import date, time, timedelta

from django.utils import timezone

from apps.chat.nlu.engine import NLUEngine
from apps.chat.coordination.context_manager import ConversationContextManager
from apps.chat.nlu.models import Intent
from apps.chat.responders import get_responder
from apps.healthcare.services import (
    get_available_doctors,
    get_facilities_for_specialty,
    get_facility_operating_hours,
)
from apps.healthcare.pharmacy_services import get_pharmacy_hours


class ConversationCoordinator:
    GREETING_RESPONSE_EN = (
        "Hello! I'm MedChat, your virtual healthcare assistant. "
        "I can help with health-related questions and healthcare services. "
        "How can I help you today?"
    )

    GREETING_RESPONSE_ID = (
        "Halo! Saya MedChat, asisten kesehatan digital Anda. "
        "Saya siap membantu pertanyaan seputar layanan kesehatan. "
        "Ada yang bisa saya bantu hari ini?"
    )

    NEXT_AVAILABILITY_SEARCH_DAYS = 90
    INDONESIAN_MONTHS = (
        "Januari",
        "Februari",
        "Maret",
        "April",
        "Mei",
        "Juni",
        "Juli",
        "Agustus",
        "September",
        "Oktober",
        "November",
        "Desember",
    )
    INDONESIAN_SPECIALTY_LABELS = {
        "General Practice": "dokter umum",
        "Cardiology": "dokter jantung",
        "Internal Medicine": "dokter penyakit dalam",
        "Pediatrics": "dokter anak",
        "Obstetrics and Gynecology": "dokter kandungan",
        "Neurology": "dokter saraf",
        "General Surgery": "dokter bedah",
        "Dermatology": "dokter kulit",
    }
    ENGLISH_SPECIALTY_LABELS = {
        "General Practice": "general practitioner",
        "Cardiology": "cardiologist",
        "Internal Medicine": "internist",
        "Pediatrics": "pediatrician",
        "Obstetrics and Gynecology": "gynecologist",
        "Neurology": "neurologist",
        "General Surgery": "surgeon",
        "Dermatology": "dermatologist",
    }

    TIME_PERIODS = {
        "MORNING": (time(0, 0), time(12, 0)),
        "AFTERNOON": (time(12, 0), time(17, 0)),
        "EVENING": (time(17, 0), time(23, 59, 59)),
    }

    def __init__(
        self,
        nlu_engine=None,
        responder_factory=None,
        availability_service=None,
        facility_directory_service=None,
        operating_hours_service=None,
        pharmacy_hours_service=None,
        now_provider=None,
        user_name=None,
    ):
        self.nlu_engine = nlu_engine or NLUEngine()
        self.context_manager = ConversationContextManager()
        self.responder_factory = responder_factory or get_responder
        self.availability_service = availability_service or get_available_doctors
        self.facility_directory_service = (
            facility_directory_service or get_facilities_for_specialty
        )
        self.operating_hours_service = (
            operating_hours_service or get_facility_operating_hours
        )
        self.pharmacy_hours_service = pharmacy_hours_service or get_pharmacy_hours
        self.now_provider = now_provider or timezone.localtime
        self.user_name = (user_name or "").strip()

        # The API view will persist this value on the Conversation model.
        self.pending_action = None

    @staticmethod
    def _get_latest_user_message(messages):
        for message in reversed(messages):
            if message.get("role", "").lower() == "user":
                return message.get("content", "")
        return ""

    @staticmethod
    def _is_indonesian(message):
        indicators = (
            "halo",
            "hai",
            "selamat",
            "saya",
            "mau",
            "untuk",
            "dokter",
            "apotek",
            "klinik",
            "buka",
            "tutup",
            "operasional",
            "tanggal",
            "hari ini",
            "besok",
            "jam berapa",
            "tersedia",
            "jadwal",
            "pagi",
            "siang",
            "sore",
            "malam",
            "kapan",
            "adanya",
            "jumat",
            "jum'at",
            "senin",
            "selasa",
            "rabu",
            "kamis",
            "sabtu",
            "minggu",
        )
        normalized = message.lower()
        return any(word in normalized for word in indicators)

    def _handle_greeting(self, message):
        if self._is_indonesian(message):
            if self.user_name:
                return (
                    f"Halo, {self.user_name}! Saya MedChat, asisten kesehatan digital Anda. "
                    "Saya siap membantu pertanyaan seputar layanan kesehatan. "
                    "Ada yang bisa saya bantu hari ini?"
                )
            return self.GREETING_RESPONSE_ID
        if self.user_name:
            return (
                f"Hello, {self.user_name}! I'm MedChat, your virtual healthcare assistant. "
                "I can help with health-related questions and healthcare services. "
                "How can I help you today?"
            )
        return self.GREETING_RESPONSE_EN

    def _handle_date_time(self, message):
        current_time = self.now_provider()
        current_date = current_time.date()

        if self._is_indonesian(message):
            weekday_names = (
                "Senin",
                "Selasa",
                "Rabu",
                "Kamis",
                "Jumat",
                "Sabtu",
                "Minggu",
            )
            return (
                f"Sekarang hari {weekday_names[current_date.weekday()]}, "
                f"{self._format_date(current_date, True)}. "
                f"Tanggal (YYYY-MM-DD): {current_date.isoformat()}. "
                f"Waktu saat ini {current_time.strftime('%H:%M:%S')}."
            )

        return (
            f"Today is {current_date.strftime('%A, %B %d, %Y')}. "
            f"Date (YYYY-MM-DD): {current_date.isoformat()}. "
            f"The current time is {current_time.strftime('%H:%M:%S')}."
        )

    @classmethod
    def _format_date(cls, value, is_indonesian):
        if is_indonesian:
            return f"{value.day} {cls.INDONESIAN_MONTHS[value.month - 1]} {value.year}"
        return value.strftime("%B %d, %Y").replace(" 0", " ")

    @classmethod
    def _display_specialty(cls, entities, is_indonesian):
        specialty = entities.get("specialty")
        if not specialty:
            return "dokter" if is_indonesian else "doctor"
        if is_indonesian:
            return entities.get(
                "specialty_label"
            ) or cls.INDONESIAN_SPECIALTY_LABELS.get(specialty, f"dokter {specialty}")
        return cls.ENGLISH_SPECIALTY_LABELS.get(specialty, specialty)

    def _get_missing_information_response(self, entities, message):
        is_indonesian = entities.get(
            "response_language"
        ) == "id" or self._is_indonesian(message)

        if not entities.get("specialty"):
            if is_indonesian:
                return "Anda ingin bertemu dokter umum atau spesialis?"
            return (
                "What type of doctor are you looking for? "
                "For example, a general practitioner, cardiologist, "
                "pediatrician, or dermatologist."
            )

        if not entities.get("date") and not entities.get("date_range"):
            clinic_name = entities.get("facility_name")
            if is_indonesian and clinic_name:
                if entities.get("clinic_selection_source") == "user":
                    return f"Baik, Anda memilih {clinic_name}. Untuk tanggal kapan Anda ingin mencari dokter tersebut?"
                specialty_label = self._display_specialty(entities, True)
                return f"Untuk {specialty_label}, tersedia di {clinic_name}. Untuk tanggal kapan Anda ingin mencari dokter tersebut?"
            if is_indonesian:
                return "Untuk tanggal kapan Anda ingin mencari dokter tersebut?"
            if clinic_name:
                if entities.get("clinic_selection_source") == "user":
                    return f"You selected {clinic_name}. Which date or week would you like me to check?"
                return f"{clinic_name} offers this specialty. Which date or week would you like me to check?"
            return "Which date or week would you like me to check?"

        return None

    @staticmethod
    def _parse_time(value):
        if isinstance(value, time):
            return value

        if not value:
            return None

        try:
            return time.fromisoformat(str(value))
        except (TypeError, ValueError):
            return None

    def _filter_doctors_by_time_period(self, doctors, time_period):
        period = self.TIME_PERIODS.get(time_period)

        if not period:
            return doctors

        period_start, period_end = period
        filtered_doctors = []

        for doctor in doctors:
            matching_intervals = []

            for interval in doctor.get("available_intervals", []):
                start = self._parse_time(interval.get("start_time"))
                end = self._parse_time(interval.get("end_time"))

                if start is None or end is None:
                    continue

                if start < period_end and end > period_start:
                    matching_intervals.append(interval)

            if matching_intervals:
                doctor_copy = dict(doctor)
                doctor_copy["available_intervals"] = matching_intervals
                filtered_doctors.append(doctor_copy)

        return filtered_doctors

    @staticmethod
    def _format_time(value):
        if isinstance(value, time):
            return value.strftime("%H:%M")
        text = str(value or "")
        try:
            return time.fromisoformat(text).strftime("%H:%M")
        except ValueError:
            return text

    @staticmethod
    def _weekday_name(value, is_indonesian):
        names = (
            ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")
            if is_indonesian
            else (
                "Monday",
                "Tuesday",
                "Wednesday",
                "Thursday",
                "Friday",
                "Saturday",
                "Sunday",
            )
        )
        return names[value.weekday()]

    def _relative_date_label(self, scheduled_date, is_indonesian):
        today = timezone.localdate()
        if scheduled_date == today:
            return "hari ini" if is_indonesian else "today"
        if scheduled_date == today + timedelta(days=1):
            return "besok" if is_indonesian else "tomorrow"
        return self._weekday_name(scheduled_date, is_indonesian)

    def _prompt_clinic_selection(self, entities, doctors, message):
        clinics = {}
        for doctor in doctors:
            facility_id = doctor.get("facility_id")
            facility_name = doctor.get("facility_name")
            if facility_id is not None and facility_name:
                clinics[facility_id] = facility_name

        options = [
            {"facility_id": facility_id, "facility_name": facility_name}
            for facility_id, facility_name in sorted(
                clinics.items(), key=lambda item: item[1].casefold()
            )
        ]
        is_indonesian = entities.get(
            "response_language"
        ) == "id" or self._is_indonesian(message)
        specialty_label = self._display_specialty(entities, is_indonesian)
        date_range = entities.get("date_range") or {}
        if date_range:
            date_context = (
                date_range.get("label", "minggu depan")
                if is_indonesian
                else (
                    "this week"
                    if date_range.get("label") == "minggu ini"
                    else "next week"
                )
            )
        elif entities.get("date"):
            try:
                selected_date = date.fromisoformat(entities["date"])
                date_context = self._relative_date_label(selected_date, is_indonesian)
            except (TypeError, ValueError):
                date_context = (
                    "tanggal yang dipilih" if is_indonesian else "the selected date"
                )
        else:
            date_context = None
        if is_indonesian:
            opening = (
                f"Untuk {date_context}, tersedia {specialty_label} di beberapa klinik:"
                if date_context
                else f"Untuk {specialty_label}, tersedia beberapa klinik:"
            )
            lines = [opening]
            lines.extend(
                f"{index}. **{option['facility_name']}**"
                for index, option in enumerate(options, start=1)
            )
            lines.append(
                "Silakan pilih klinik dengan menyebutkan nomor atau nama klinik."
            )
        else:
            opening = (
                f"For {date_context}, several clinics have available {specialty_label} appointments:"
                if date_context
                else f"Several clinics have available {specialty_label} appointments:"
            )
            lines = [opening]
            lines.extend(
                f"{index}. **{option['facility_name']}**"
                for index, option in enumerate(options, start=1)
            )
            lines.append("Please choose a clinic by number or name.")

        selection_entities = {**entities, "clinic_options": options}
        selection_entities.setdefault(
            "response_language", "id" if is_indonesian else "en"
        )
        self.pending_action = {
            "intent": Intent.FIND_AVAILABLE_DOCTORS,
            "entities": selection_entities,
            "awaiting": "clinic",
            "status": "active",
            "created_at": (self.pending_action or {}).get("created_at"),
            "updated_at": timezone.now().isoformat(),
        }
        return "\n".join(lines)

    @staticmethod
    def _find_clinic_option(options, message):
        normalized = (message or "").strip().casefold()
        numeric_choice = normalized.rstrip(".").strip()
        if numeric_choice.isdigit():
            index = int(numeric_choice) - 1
            if 0 <= index < len(options):
                return options[index]
            return None
        return next(
            (
                option
                for option in options
                if option.get("facility_name", "").casefold() == normalized
            ),
            None,
        )

    def _handle_clinic_selection(self, pending_action, message):
        entities = dict(pending_action.get("entities", {}))
        options = entities.get("clinic_options", [])
        selected = self._find_clinic_option(options, message)
        if selected is None:
            is_indonesian = entities.get("response_language") == "id"
            if is_indonesian:
                return "Pilihan klinik belum dikenali. Silakan pilih nomor atau nama klinik dari daftar."
            return "I couldn't match that clinic. Please choose a number or clinic name from the list."

        entities["facility_id"] = selected["facility_id"]
        entities["facility_name"] = selected["facility_name"]
        entities["clinic_selection_source"] = "user"
        entities.pop("clinic_options", None)
        self.pending_action = {
            **pending_action,
            "entities": entities,
            "awaiting": None,
            "status": "active",
            "updated_at": timezone.now().isoformat(),
        }
        response = self._handle_doctor_availability(entities, message)
        if not (
            self.pending_action and self.pending_action.get("awaiting") == "clinic"
        ):
            awaiting = (
                None if entities.get("date") or entities.get("date_range") else ["date"]
            )
            self.pending_action = {
                "intent": Intent.FIND_AVAILABLE_DOCTORS,
                "entities": entities,
                "awaiting": awaiting,
                "status": "completed" if awaiting is None else "active",
                "created_at": pending_action.get("created_at"),
                "updated_at": timezone.now().isoformat(),
            }
        return response

    @classmethod
    def _format_schedule_entries(cls, doctors):
        lines = []
        for doctor in doctors:
            for interval in doctor.get("available_intervals", []):
                start = cls._format_time(interval.get("start_time"))
                end = cls._format_time(interval.get("end_time"))
                lines.append(f"- {start}–{end} — **{doctor['doctor_name']}**")
        return lines

    def _format_schedule_for_date(
        self, doctors, scheduled_date, entities, is_indonesian
    ):
        specialty_label = self._display_specialty(entities, is_indonesian)
        clinic_name = entities.get("facility_name") or doctors[0].get(
            "facility_name", ""
        )
        weekday = self._weekday_name(scheduled_date, is_indonesian)
        display_date = self._format_date(scheduled_date, is_indonesian)
        if is_indonesian:
            relative = self._relative_date_label(scheduled_date, True)
            lines = [
                f"Untuk {relative}, ada {specialty_label}.",
                "",
                f"Jadwal untuk **{weekday}, {display_date}** di **{clinic_name}**:",
                "",
            ]
        else:
            relative = self._relative_date_label(scheduled_date, False)
            lines = [
                f"There are {specialty_label} appointments for {relative}.",
                "",
                f"Schedule for **{weekday}, {display_date}** at **{clinic_name}**:",
                "",
            ]
        lines.extend(self._format_schedule_entries(doctors))
        return "\n".join(lines).rstrip()

    def _handle_date_range_availability(self, entities, message):
        date_range = entities.get("date_range") or {}
        try:
            start_date = date.fromisoformat(date_range["start_date"])
            end_date = date.fromisoformat(date_range["end_date"])
        except (KeyError, TypeError, ValueError):
            if entities.get("response_language") == "id" or self._is_indonesian(
                message
            ):
                return "Saya belum dapat memahami rentang tanggal yang dimaksud. Bisa disebutkan kembali?"
            return "I couldn't understand that date range. Could you clarify it?"

        today = timezone.localdate()
        if start_date < today:
            start_date = today
        if end_date < start_date:
            return (
                "Rentang tanggal yang diminta sudah berlalu."
                if entities.get("response_language") == "id"
                else "That date range is in the past."
            )

        schedules_by_date = {}
        all_doctors = []
        current = start_date
        while current <= end_date:
            doctors = self.availability_service(
                scheduled_date=current,
                specialty=entities.get("specialty"),
                facility_id=entities.get("facility_id"),
            )
            doctors = self._filter_doctors_by_time_period(
                doctors, entities.get("time_period")
            )
            if doctors:
                schedules_by_date[current] = doctors
                all_doctors.extend(doctors)
            current += timedelta(days=1)

        is_indonesian = entities.get(
            "response_language"
        ) == "id" or self._is_indonesian(message)
        if not all_doctors:
            specialty_label = self._display_specialty(entities, is_indonesian)
            period_text = entities.get("time_period")
            if is_indonesian:
                period_suffix = (
                    f" pada periode {period_text.lower()}" if period_text else ""
                )
                return (
                    f"Maaf, tidak ada jadwal {specialty_label} yang tersedia "
                    f"pada periode {self._format_date(start_date, True)} "
                    f"sampai {self._format_date(end_date, True)}{period_suffix}."
                )
            period_suffix = f" during the {period_text.lower()}" if period_text else ""
            return (
                f"Sorry, no {specialty_label} appointments are available from "
                f"{self._format_date(start_date, False)} to "
                f"{self._format_date(end_date, False)}{period_suffix}."
            )

        clinic_ids = {doctor.get("facility_id") for doctor in all_doctors}
        if entities.get("facility_id") is None and len(clinic_ids) > 1:
            return self._prompt_clinic_selection(entities, all_doctors, message)

        first_date = min(schedules_by_date)
        first_doctors = schedules_by_date[first_date]
        clinic_name = entities.get("facility_name") or first_doctors[0].get(
            "facility_name", ""
        )
        entities["facility_name"] = clinic_name
        specialty_label = self._display_specialty(entities, is_indonesian)
        weekday = self._weekday_name(first_date, is_indonesian)
        display_date = self._format_date(first_date, is_indonesian)
        period_label = date_range.get("label", "minggu depan")
        english_period = {
            "minggu ini": "this week",
            "minggu depan": "next week",
            "bulan ini": "this month",
            "bulan depan": "next month",
            "this week": "this week",
            "next week": "next week",
            "this month": "this month",
            "next month": "next month",
        }.get(period_label, period_label)
        if is_indonesian:
            lines = [
                f"Untuk {period_label}, jadwal {specialty_label} terdekat tersedia pada **{weekday}, {display_date}** di **{clinic_name}**:",
                "",
            ]
        else:
            lines = [
                f"The nearest {specialty_label} appointments {english_period} are on **{weekday}, {display_date}** at **{clinic_name}**:",
                "",
            ]
        lines.extend(self._format_schedule_entries(first_doctors))
        other_dates = sorted(
            value for value in schedules_by_date if value != first_date
        )
        if other_dates:
            if is_indonesian:
                lines.extend(["", f"Hari lainnya yang tersedia {period_label}:"])
            else:
                lines.extend(["", f"Other available days {english_period}:"])
            for value in other_dates:
                lines.append(
                    f"- **{self._weekday_name(value, is_indonesian)}, {self._format_date(value, is_indonesian)}**"
                )
        elif is_indonesian:
            lines.extend(["", f"Tidak ada jadwal lain yang tersedia {period_label}."])
        else:
            lines.extend(["", f"There are no other available days {english_period}."])
        return "\n".join(lines)

    def _handle_doctor_availability(self, entities, message):
        specialty = entities.get("specialty")
        time_period = entities.get("time_period")
        facility_id = entities.get("facility_id")
        is_indonesian = entities.get(
            "response_language"
        ) == "id" or self._is_indonesian(message)

        missing_response = self._get_missing_information_response(entities, message)
        if missing_response:
            return missing_response

        if entities.get("date_range"):
            return self._handle_date_range_availability(entities, message)

        requested_date = entities.get("date")
        try:
            scheduled_date = date.fromisoformat(requested_date)
        except (TypeError, ValueError):
            if is_indonesian:
                return "Saya belum dapat memahami tanggal yang dimaksud. Bisa disebutkan kembali tanggalnya?"
            return "I couldn't understand the requested date. Could you clarify it?"

        local_today = timezone.localdate()
        if scheduled_date < local_today:
            if is_indonesian:
                return "Saya hanya dapat memeriksa jadwal dokter untuk hari ini atau tanggal mendatang."
            return "I can only check doctor schedules for today or a future date."

        available_doctors = self.availability_service(
            scheduled_date=scheduled_date,
            specialty=specialty,
            facility_id=facility_id,
        )
        available_doctors = self._filter_doctors_by_time_period(
            available_doctors, time_period
        )

        if not available_doctors:
            display_specialty = self._display_specialty(entities, is_indonesian)
            display_date = self._format_date(scheduled_date, is_indonesian)
            period_suffix = (
                f" pada periode {time_period.lower()}"
                if is_indonesian and time_period
                else (f" during the {time_period.lower()}" if time_period else "")
            )
            if is_indonesian:
                return f"Maaf, untuk tanggal {display_date}, tidak ada {display_specialty} yang tersedia{period_suffix}."
            return f"Sorry, no {display_specialty} is available on {display_date}{period_suffix}."

        clinic_ids = {doctor.get("facility_id") for doctor in available_doctors}
        if facility_id is None and len(clinic_ids) > 1:
            return self._prompt_clinic_selection(entities, available_doctors, message)

        if not entities.get("facility_name"):
            entities = dict(entities)
            entities["facility_name"] = available_doctors[0].get("facility_name", "")
        return self._format_schedule_for_date(
            available_doctors,
            scheduled_date,
            entities,
            is_indonesian,
        )

    @staticmethod
    def _is_next_available_question(message):
        normalized = " ".join((message or "").lower().strip().split())
        phrases = (
            "kapan adanya",
            "adanya kapan",
            "kapan tersedia",
            "kapan ada",
            "jadwal terdekat",
            "tanggal berapa tersedia",
            "kapan dokter tersedia",
            "when are they available",
            "when are you available",
            "when is the next",
            "next available",
            "earliest availability",
            "when can i see",
        )
        return any(phrase in normalized for phrase in phrases)

    def _handle_next_available_doctor(self, entities, message):
        specialty = entities.get("specialty")
        facility_id = entities.get("facility_id")
        time_period = entities.get("time_period")
        is_indonesian = self._is_indonesian(message)

        if not specialty:
            self.pending_action = None
            return self._get_missing_information_response(entities, message)

        today = timezone.localdate()
        last_date_value = entities.get("last_searched_date") or entities.get("date")
        try:
            last_date = (
                date.fromisoformat(last_date_value) if last_date_value else today
            )
        except (TypeError, ValueError):
            last_date = today

        search_from = max(today, last_date + timedelta(days=1))
        for offset in range(self.NEXT_AVAILABILITY_SEARCH_DAYS):
            candidate_date = search_from + timedelta(days=offset)
            doctors = self.availability_service(
                scheduled_date=candidate_date,
                specialty=specialty,
                facility_id=facility_id,
            )
            doctors = self._filter_doctors_by_time_period(doctors, time_period)
            if doctors:
                display_specialty = self._display_specialty(entities, is_indonesian)
                display_date = self._format_date(candidate_date, is_indonesian)
                updated_entities = dict(entities)
                updated_entities["date"] = candidate_date.isoformat()
                updated_entities["date_range"] = None
                updated_entities["last_searched_date"] = candidate_date.isoformat()
                clinic_ids = {doctor.get("facility_id") for doctor in doctors}
                if facility_id is None and len(clinic_ids) > 1:
                    return self._prompt_clinic_selection(
                        updated_entities, doctors, message
                    )
                clinic_name = updated_entities.get("facility_name") or doctors[0].get(
                    "facility_name", ""
                )
                weekday = self._weekday_name(candidate_date, is_indonesian)
                if is_indonesian:
                    response = (
                        f"Jadwal terdekat {display_specialty} tersedia "
                        f"pada **{weekday}, {display_date}** di **{clinic_name}**:\n\n"
                    )
                else:
                    response = (
                        f"The next available {display_specialty} schedule is "
                        f"on **{weekday}, {display_date}** at **{clinic_name}**:\n\n"
                    )
                response += "\n".join(self._format_schedule_entries(doctors))
                self.pending_action = {
                    "intent": Intent.FIND_AVAILABLE_DOCTORS,
                    "entities": updated_entities,
                    "awaiting": None,
                    "status": "completed",
                    "created_at": entities.get("created_at"),
                    "updated_at": timezone.now().isoformat(),
                }
                return response

        display_specialty = self._display_specialty(entities, is_indonesian)
        if is_indonesian:
            response = (
                f"Maaf, saya tidak menemukan jadwal {display_specialty} "
                f"yang tersedia dalam {self.NEXT_AVAILABILITY_SEARCH_DAYS} hari ke depan."
            )
        else:
            response = (
                f"Sorry, I couldn't find an available {display_specialty} "
                f"within the next {self.NEXT_AVAILABILITY_SEARCH_DAYS} days."
            )
        updated_entities = dict(entities)
        updated_entities["last_searched_date"] = (
            search_from + timedelta(days=self.NEXT_AVAILABILITY_SEARCH_DAYS - 1)
        ).isoformat()
        self.pending_action = {
            "intent": Intent.FIND_AVAILABLE_DOCTORS,
            "entities": updated_entities,
            "awaiting": None,
            "status": "completed",
            "created_at": entities.get("created_at"),
            "updated_at": timezone.now().isoformat(),
        }
        return response

    def _handle_clinic_hours(self, facility_id, message):
        is_indonesian = self._is_indonesian(message)
        hours = self.operating_hours_service(facility_id=facility_id)

        if not hours:
            if is_indonesian:
                return (
                    "Maaf, jam operasional klinik belum tersedia. "
                    "Silakan hubungi fasilitas kesehatan terkait "
                    "untuk informasi lebih lanjut."
                )

            return (
                "Sorry, the clinic's operating hours are not configured yet. "
                "Please contact the healthcare facility for more information."
            )

        lines = [
            (
                "Berikut jam operasional fasilitas kesehatan:"
                if is_indonesian
                else "Here are the healthcare facility operating hours:"
            )
        ]

        grouped = {}
        for item in hours:
            grouped.setdefault(item["facility_name"], []).append(item)

        for facility_name, entries in grouped.items():
            lines.extend(["", f"{facility_name}:"])

            for entry in entries:
                if entry["is_closed"]:
                    detail = "Tutup" if is_indonesian else "Closed"
                else:
                    detail = (
                        f"{entry['opens_at']:%H:%M} - " f"{entry['closes_at']:%H:%M}"
                    )

                lines.append(f"- {entry['weekday']}: {detail}")

                if entry.get("notes"):
                    lines.append(f"  {entry['notes']}")

        return "\n".join(lines)

    def _start_or_continue_doctor_request(
        self,
        nlu_entities,
        message,
        existing_pending_action=None,
    ):
        previous_specialty = (
            (existing_pending_action or {}).get("entities", {}).get("specialty")
        )
        pending, _ = self.context_manager.resolve(
            existing_pending_action,
            incoming_intent=Intent.FIND_AVAILABLE_DOCTORS,
            entities=nlu_entities,
            message=message,
        )
        entities = dict(pending.get("entities", {}))
        entities.setdefault(
            "response_language", "id" if self._is_indonesian(message) else "en"
        )
        # A newly supplied date/date range replaces the previous date selection.
        if nlu_entities.get("date_range") is not None:
            entities["date"] = None
        elif nlu_entities.get("date") is not None:
            entities["date_range"] = None
        # A specialty change invalidates a previously selected clinic because
        # not every clinic necessarily offers every specialty.
        if (
            nlu_entities.get("specialty") is not None
            and previous_specialty is not None
            and nlu_entities.get("specialty") != previous_specialty
        ):
            entities["facility_id"] = nlu_entities.get("facility_id")
            entities["facility_name"] = None
        # If the specialty changes, replace its display label as well. A null
        # label means the latest user phrasing did not supply an Indonesian
        # label, so retaining the previous specialty's label would be wrong.
        if nlu_entities.get("specialty") is not None:
            entities["specialty_label"] = nlu_entities.get("specialty_label")
        # When the date is not known yet, first discover which facilities offer
        # this specialty. Ask the patient to choose only when multiple clinics
        # match; a single clinic is selected automatically.
        if (
            entities.get("specialty")
            and not entities.get("facility_id")
            and not entities.get("date")
            and not entities.get("date_range")
        ):
            clinics = self.facility_directory_service(specialty=entities["specialty"])
            if len(clinics) > 1:
                pending["entities"] = entities
                self.pending_action = pending
                return self._prompt_clinic_selection(entities, clinics, message)
            if len(clinics) == 1:
                entities["facility_id"] = clinics[0]["facility_id"]
                entities["facility_name"] = clinics[0]["facility_name"]
                entities["clinic_selection_source"] = "automatic"
            else:
                specialty_label = self._display_specialty(
                    entities,
                    entities.get("response_language") == "id",
                )
                self.pending_action = {
                    "intent": Intent.FIND_AVAILABLE_DOCTORS,
                    "entities": entities,
                    "awaiting": None,
                    "status": "completed",
                    "created_at": pending.get("created_at"),
                    "updated_at": timezone.now().isoformat(),
                }
                if entities.get("response_language") == "id":
                    return f"Maaf, belum ada klinik yang terdaftar untuk {specialty_label}."
                return f"Sorry, no clinic is currently listed for {specialty_label}."

        missing = [key for key in ("specialty",) if not entities.get(key)]
        if not entities.get("date") and not entities.get("date_range"):
            missing.append("date")
        if missing:
            pending["entities"] = entities
            pending["awaiting"] = missing
            pending.pop("status", None)
            self.pending_action = pending
            return self._get_missing_information_response(entities, message)

        response = self._handle_doctor_availability(entities, message)
        if self.pending_action and self.pending_action.get("awaiting") == "clinic":
            return response
        # Keep the completed search context so a follow-up can ask for the
        # nearest future availability without repeating the specialty.
        try:
            searched_date = date.fromisoformat(entities["date"])
            entities["last_searched_date"] = searched_date.isoformat()
        except (TypeError, ValueError):
            pass
        self.pending_action = {
            "intent": Intent.FIND_AVAILABLE_DOCTORS,
            "entities": entities,
            "awaiting": None,
            "status": "completed",
            "created_at": pending.get("created_at"),
            "updated_at": timezone.now().isoformat(),
            "entity_provenance": pending.get("entity_provenance", {}),
        }
        return response

    def _handle_pharmacy_hours(self, entities, message):
        """Answer pharmacy-hours questions from the configured directory."""
        entities = dict(entities or {})
        requested_date = entities.get("date")
        try:
            requested_date = (
                date.fromisoformat(requested_date)
                if requested_date
                else timezone.localdate()
            )
        except (TypeError, ValueError):
            requested_date = timezone.localdate()

        pharmacies = self.pharmacy_hours_service(requested_date=requested_date)
        if not pharmacies:
            if self._is_indonesian(message):
                return "Informasi jam operasional apotek belum tersedia. Silakan lengkapi konfigurasi apotek terlebih dahulu."
            return "Pharmacy information is not configured yet. Please add pharmacy data first."

        weekday_names_id = (
            "Senin",
            "Selasa",
            "Rabu",
            "Kamis",
            "Jumat",
            "Sabtu",
            "Minggu",
        )
        weekday_names_en = (
            "Monday",
            "Tuesday",
            "Wednesday",
            "Thursday",
            "Friday",
            "Saturday",
            "Sunday",
        )
        is_indonesian = self._is_indonesian(message)
        day_name = (
            weekday_names_id[requested_date.weekday()]
            if is_indonesian
            else weekday_names_en[requested_date.weekday()]
        )
        if is_indonesian:
            lines = [
                f"Jam operasional apotek pada hari {day_name} ({requested_date.isoformat()}):"
            ]
        else:
            lines = [
                f"Pharmacy opening hours for {day_name} ({requested_date.isoformat()}):"
            ]

        for pharmacy in pharmacies:
            lines.append("")
            lines.append(f"- {pharmacy['name']}")
            if pharmacy.get("address"):
                lines.append(
                    f"  Alamat: {pharmacy['address']}"
                    if is_indonesian
                    else f"  Address: {pharmacy['address']}"
                )
            if pharmacy.get("is_closed"):
                lines.append("  Tutup" if is_indonesian else "  Closed")
            elif pharmacy.get("opens_at") and pharmacy.get("closes_at"):
                lines.append(
                    f"  Jam buka: {pharmacy['opens_at']} - {pharmacy['closes_at']}"
                    if is_indonesian
                    else f"  Hours: {pharmacy['opens_at']} - {pharmacy['closes_at']}"
                )
            else:
                lines.append(
                    "  Jam operasional belum diatur"
                    if is_indonesian
                    else "  Hours not configured"
                )
            if pharmacy.get("phone"):
                lines.append(
                    f"  Telepon: {pharmacy['phone']}"
                    if is_indonesian
                    else f"  Phone: {pharmacy['phone']}"
                )
        return "\n".join(lines)

    @staticmethod
    def _is_booking_request(message):
        normalized = " ".join((message or "").lower().strip().split())
        phrases = (
            "saya mau booking",
            "mau booking",
            "ingin booking",
            "saya ingin booking",
            "saya mau buat janji",
            "mau buat janji",
            "ingin buat janji",
            "saya mau pesan jadwal",
            "book appointment",
            "i want to book",
            "i'd like to book",
            "i would like to book",
            "make an appointment",
            "schedule an appointment",
        )
        return any(phrase in normalized for phrase in phrases)

    def _handle_booking_request(self, message):
        is_indonesian = self._is_indonesian(message)
        marker = "\n\n[[MEDCHAT_BOOKING_BUTTON]]"
        if is_indonesian:
            return "Anda dapat melakukan booking dengan mengklik button dibawah." + marker
        return "You can book an appointment by clicking the button below." + marker

    @staticmethod
    def _is_cancellation_request(message):
        normalized = " ".join((message or "").lower().strip().split())
        phrases = (
            "saya mau cancel",
            "mau cancel appointment",
            "ingin cancel appointment",
            "saya ingin membatalkan",
            "saya mau membatalkan",
            "mau membatalkan",
            "ingin membatalkan",
            "mau saya batalkan",
            "ingin saya batalkan",
            "saya ingin batalkan",
            "saya mau batalkan",
            "batalkan appointment",
            "batalkan janji",
            "batalkan booking",
            "batalkan jadwal",
            "cancel appointment",
            "i want to cancel",
            "i'd like to cancel",
            "i would like to cancel",
            "cancel my appointment",
            "cancel an appointment",
        )
        return any(phrase in normalized for phrase in phrases)

    def _handle_cancellation_request(self, message):
        marker = "\n\n[[MEDCHAT_CANCEL_APPOINTMENTS]]"
        if self._is_indonesian(message):
            return "Berikut jadwal appointment Anda yang masih aktif. Pilih jadwal yang ingin dibatalkan." + marker
        return "Here are your active appointments. Choose the appointment you want to cancel." + marker

    def process(self, messages, pending_action=None):
        self.pending_action = pending_action
        if not messages:
            return "Please send a message so I can help you."

        latest_message = self._get_latest_user_message(messages)
        if not latest_message.strip():
            return "I couldn't find a user message to process."

        if pending_action and self.context_manager.is_expired(pending_action):
            pending_action = None
            self.pending_action = None

        # Booking is an explicit navigation action, not a doctor-availability
        # query. Keep the chat response compact and let Flutter open the same
        # booking experience used by the toolbar calendar button.
        if self._is_booking_request(latest_message):
            self.pending_action = None
            return self._handle_booking_request(latest_message)

        if self._is_cancellation_request(latest_message):
            self.pending_action = None
            return self._handle_cancellation_request(latest_message)

        # Numbered clinic choices are deterministic; resolve them before the
        # ML classifier so a simple "1" never needs an AI/ML round trip.
        if pending_action and pending_action.get("awaiting") == "clinic":
            clinic_options = pending_action.get("entities", {}).get(
                "clinic_options", []
            )
            normalized_choice = latest_message.strip().rstrip(".").strip()
            exact_clinic_name = any(
                option.get("facility_name", "").casefold()
                == latest_message.strip().casefold()
                for option in clinic_options
            )
            if normalized_choice.isdigit() or exact_clinic_name:
                return self._handle_clinic_selection(pending_action, latest_message)

        latest_user_index = next(
            index
            for index in range(len(messages) - 1, -1, -1)
            if messages[index].get("role", "").lower() == "user"
        )
        conversation_context = messages[:latest_user_index]
        nlu_result = self.nlu_engine.process(
            latest_message,
            context=conversation_context,
        )
        detected_intents = nlu_result.detected_intents

        # A pharmacy-hours request is a distinct task and must take precedence
        # over any previously active doctor-availability context.
        if Intent.FIND_PHARMACY_HOURS in detected_intents:
            self.pending_action, _ = self.context_manager.resolve(
                pending_action,
                incoming_intent=Intent.FIND_PHARMACY_HOURS,
                entities=nlu_result.entities,
                message=latest_message,
            )
            pharmacy_entities = dict(nlu_result.entities or {})
            return self._handle_pharmacy_hours(pharmacy_entities, latest_message)

        # Keep a pharmacy task active for short follow-ups, but never allow it
        # to consume a clearly recognized new doctor task.
        has_pharmacy_context = (
            pending_action
            and pending_action.get("intent") == Intent.FIND_PHARMACY_HOURS
        )
        if has_pharmacy_context:
            # A short follow-up such as "Kalau hari Minggu?" belongs to the
            # active pharmacy task even if the ML classifier guesses a doctor
            # intent. Switch domains only when the user explicitly mentions a
            # doctor/specialty request.
            normalized_message = latest_message.lower()
            explicitly_requests_doctor = nlu_result.entities.get(
                "specialty"
            ) is not None or any(
                token in normalized_message
                for token in (
                    "dokter",
                    "doctor",
                    "cardiologist",
                    "pediatrician",
                    "dermatologist",
                    "dokter umum",
                )
            )
            if (
                explicitly_requests_doctor
                and Intent.FIND_AVAILABLE_DOCTORS in detected_intents
            ):
                self.pending_action = None
            elif self.context_manager.is_follow_up(latest_message):
                pharmacy_entities = self.nlu_engine.entity_extractor.extract(
                    latest_message
                )
                self.pending_action, _ = self.context_manager.resolve(
                    pending_action,
                    entities=pharmacy_entities,
                    message=latest_message,
                )
                return self._handle_pharmacy_hours(
                    self.pending_action.get("entities", pharmacy_entities),
                    latest_message,
                )
            else:
                self.pending_action = None

        if self.context_manager.is_explicit_reset(latest_message):
            self.pending_action = None
            if self._is_indonesian(latest_message):
                return "Baik, kita mulai topik baru. Ada yang bisa saya bantu?"
            return "Sure, let's start a new topic. How can I help?"

        has_doctor_context = (
            pending_action
            and pending_action.get("intent") == Intent.FIND_AVAILABLE_DOCTORS
        )
        if has_doctor_context:
            if pending_action.get("awaiting") == "clinic":
                return self._handle_clinic_selection(pending_action, latest_message)

            entities = dict(pending_action.get("entities", {}))
            follow_up_entities = self.nlu_engine.entity_extractor.extract(
                latest_message
            )
            if follow_up_entities.get("date_range") is not None:
                entities["date_range"] = follow_up_entities["date_range"]
                entities["date"] = None
            elif follow_up_entities.get("date") is not None:
                entities["date"] = follow_up_entities["date"]
                entities["date_range"] = None
            for key in ("specialty", "time_period", "facility_id"):
                if follow_up_entities.get(key) is not None:
                    entities[key] = follow_up_entities[key]
            if follow_up_entities.get("specialty") is not None:
                entities["specialty_label"] = follow_up_entities.get("specialty_label")

            if pending_action.get("status") == "completed":
                # An explicit date or date range (for example, "bulan depan")
                # must take precedence over a classifier's next-availability
                # prediction. Otherwise a month request can be mistaken for a
                # request to find the next available day and reuse the old week.
                has_explicit_date_selection = (
                    follow_up_entities.get("date_range") is not None
                    or follow_up_entities.get("date") is not None
                )
                if not has_explicit_date_selection and (
                    Intent.FIND_NEXT_AVAILABLE_DOCTOR in detected_intents
                    or self._is_next_available_question(latest_message)
                ):
                    return self._handle_next_available_doctor(entities, latest_message)

                # A newly detected availability request can start a fresh search.
                if Intent.FIND_AVAILABLE_DOCTORS in detected_intents:
                    return self._start_or_continue_doctor_request(
                        nlu_result.entities,
                        latest_message,
                        existing_pending_action=pending_action,
                    )

                # A partial follow-up updates only the mentioned slots while
                # retaining the rest of the active doctor-search context.
                if any(
                    follow_up_entities.get(key) is not None
                    for key in (
                        "specialty",
                        "specialty_label",
                        "date",
                        "date_range",
                        "time_period",
                        "facility_id",
                    )
                ):
                    return self._start_or_continue_doctor_request(
                        follow_up_entities,
                        latest_message,
                        existing_pending_action=pending_action,
                    )

                # Do not let completed doctor context hijack unrelated messages.
                self.pending_action = None
            else:
                return self._start_or_continue_doctor_request(
                    follow_up_entities,
                    latest_message,
                    existing_pending_action=pending_action,
                )

        if detected_intents == (Intent.GREETING,):
            return self._handle_greeting(latest_message)

        if detected_intents == (Intent.DATE_TIME,):
            return self._handle_date_time(latest_message)

        handled_responses = []
        if Intent.FIND_NEXT_AVAILABLE_DOCTOR in detected_intents:
            handled_responses.append(
                self._handle_next_available_doctor(
                    nlu_result.entities,
                    latest_message,
                )
            )

        if Intent.FIND_AVAILABLE_DOCTORS in detected_intents:
            handled_responses.append(
                self._start_or_continue_doctor_request(
                    nlu_result.entities,
                    latest_message,
                )
            )

        if Intent.FIND_CLINIC_HOURS in detected_intents:
            handled_responses.append(
                self._handle_clinic_hours(
                    nlu_result.entities.get("facility_id"),
                    latest_message,
                )
            )

        if handled_responses:
            return "\n\n".join(handled_responses)

        responder = self.responder_factory()
        return responder.generate_response(messages)
