from datetime import date, time, timedelta

from django.utils import timezone

from apps.chat.nlu.engine import NLUEngine
from apps.chat.nlu.models import Intent
from apps.chat.responders import get_responder
from apps.healthcare.services import (
    get_available_doctors,
    get_facility_operating_hours,
)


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
        operating_hours_service=None,
        now_provider=None,
    ):
        self.nlu_engine = nlu_engine or NLUEngine()
        self.responder_factory = responder_factory or get_responder
        self.availability_service = availability_service or get_available_doctors
        self.operating_hours_service = (
            operating_hours_service or get_facility_operating_hours
        )
        self.now_provider = now_provider or timezone.localtime

        # The API view will persist this value on the Conversation model.
        self.pending_action = None

    @staticmethod
    def _get_latest_user_message(messages):
        for message in reversed(messages):
            if message.get("role", "").lower() == "user":
                return message.get("content", "")
        return ""

    @staticmethod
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
            return self.GREETING_RESPONSE_ID
        return self.GREETING_RESPONSE_EN

    def _handle_date_time(self, message):
        current_time = self.now_provider()
        current_date = current_time.date()

        if self._is_indonesian(message):
            return (
                f"Sekarang hari {current_date.strftime('%A')}, "
                f"{current_date.isoformat()}. "
                f"Waktu saat ini {current_time.strftime('%H:%M:%S')}."
            )

        return (
            f"Today is {current_date.strftime('%A, %B %d, %Y')}. "
            f"The current time is {current_time.strftime('%H:%M:%S')}."
        )

    def _get_missing_information_response(self, entities, message):
        is_indonesian = self._is_indonesian(message)

        if not entities.get("specialty"):
            if is_indonesian:
                return (
                    "Anda mencari dokter spesialis apa? "
                    "Contohnya dokter umum, jantung, anak, atau kulit."
                )
            return (
                "Which medical specialty are you looking for? "
                "For example, General Practice, Cardiology, "
                "Pediatrics, or Dermatology."
            )

        if not entities.get("date"):
            if is_indonesian:
                return "Untuk tanggal kapan Anda ingin mencari dokter tersebut?"
            return "Which date would you like me to check?"

        return None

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

    def _handle_doctor_availability(self, entities, message):
        specialty = entities.get("specialty")
        requested_date = entities.get("date")
        time_period = entities.get("time_period")
        facility_id = entities.get("facility_id")
        is_indonesian = self._is_indonesian(message)

        missing_response = self._get_missing_information_response(entities, message)
        if missing_response:
            return missing_response

        try:
            scheduled_date = date.fromisoformat(requested_date)
        except (TypeError, ValueError):
            if is_indonesian:
                return (
                    "Saya belum dapat memahami tanggal yang dimaksud. "
                    "Bisa disebutkan kembali tanggalnya?"
                )
            return "I couldn't understand the requested date. Could you clarify it?"

        local_today = timezone.localdate()
        if scheduled_date < local_today:
            if is_indonesian:
                return (
                    "Saya hanya dapat memeriksa jadwal dokter "
                    "untuk hari ini atau tanggal mendatang."
                )
            return "I can only check doctor schedules for today or a future date."

        available_doctors = self.availability_service(
            scheduled_date=scheduled_date,
            specialty=specialty,
            facility_id=facility_id,
        )
        available_doctors = self._filter_doctors_by_time_period(
            available_doctors,
            time_period,
        )

        if not available_doctors:
            if is_indonesian:
                period_text = (
                    f" untuk periode {time_period.lower()}" if time_period else ""
                )
                return (
                    f"Maaf, tidak ada dokter {specialty} yang tersedia "
                    f"pada {scheduled_date.isoformat()}{period_text}."
                )
            period_text = f" during the {time_period.lower()}" if time_period else ""
            return (
                f"Sorry, no {specialty} doctors are available "
                f"on {scheduled_date.isoformat()}{period_text}."
            )

        return self._format_doctor_results(
            available_doctors,
            scheduled_date,
            specialty,
            time_period,
            is_indonesian,
        )

    @staticmethod
    def _format_doctor_results(
        doctors,
        scheduled_date,
        specialty,
        time_period,
        is_indonesian,
    ):
        period_text = (
            (f" untuk periode {time_period.lower()}" if time_period else "")
            if is_indonesian
            else (f" during the {time_period.lower()}" if time_period else "")
        )
        if is_indonesian:
            lines = [
                f"Berikut dokter {specialty} yang tersedia "
                f"pada {scheduled_date.isoformat()}{period_text}:"
            ]
        else:
            lines = [
                f"Here are the available {specialty} doctors "
                f"for {scheduled_date.isoformat()}{period_text}:"
            ]

        for doctor in doctors:
            lines.append("")
            lines.append(f"- {doctor['doctor_name']}")
            lines.append(f"  Facility: {doctor['facility_name']}")
            if doctor.get("department"):
                lines.append(f"  Department: {doctor['department']}")
            working_hours = doctor.get("working_hours", {})
            if working_hours:
                lines.append(
                    "  Working hours: "
                    f"{working_hours.get('start_time')} - "
                    f"{working_hours.get('end_time')}"
                )
            intervals = doctor.get("available_intervals", [])
            if intervals:
                lines.append(
                    "  Waktu tersedia:" if is_indonesian else "  Available times:"
                )
                for interval in intervals:
                    lines.append(
                        f"    {interval['start_time']} - {interval['end_time']}"
                    )
        return "\n".join(lines)

    @staticmethod
    def _is_next_available_question(message):
        normalized = " ".join(message.lower().strip().split())
        phrases = (
            "kapan adanya",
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
                response = self._format_doctor_results(
                    doctors,
                    candidate_date,
                    specialty,
                    time_period,
                    is_indonesian,
                )
                if is_indonesian:
                    response = (
                        f"Jadwal terdekat dokter {specialty} yang tersedia "
                        f"adalah {candidate_date.isoformat()}:\n\n"
                        + response.split("\n", 1)[1]
                    )
                else:
                    response = (
                        f"The next available {specialty} doctor schedule is "
                        f"{candidate_date.isoformat()}:\n\n"
                        + response.split("\n", 1)[1]
                    )
                updated_entities = dict(entities)
                updated_entities["date"] = candidate_date.isoformat()
                updated_entities["last_searched_date"] = candidate_date.isoformat()
                self.pending_action = {
                    "intent": Intent.FIND_AVAILABLE_DOCTORS,
                    "entities": updated_entities,
                    "awaiting": None,
                    "status": "completed",
                }
                return response

        if is_indonesian:
            response = (
                f"Maaf, saya tidak menemukan jadwal dokter {specialty} "
                f"yang tersedia dalam {self.NEXT_AVAILABILITY_SEARCH_DAYS} hari ke depan."
            )
        else:
            response = (
                f"Sorry, I couldn't find an available {specialty} doctor "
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
        if existing_pending_action:
            pending = dict(existing_pending_action)
            entities = dict(pending.get("entities", {}))
        else:
            pending = {
                "intent": Intent.FIND_AVAILABLE_DOCTORS,
                "entities": {},
                "awaiting": None,
            }
            entities = {}

        # Update only values explicitly extracted from the latest user message.
        for key in ("specialty", "date", "time_period", "facility_id"):
            new_value = nlu_entities.get(key)
            if new_value is not None:
                entities[key] = new_value

        pending["entities"] = entities
        missing = [key for key in ("specialty", "date") if not entities.get(key)]
        if missing:
            pending["awaiting"] = missing
            pending.pop("status", None)
            self.pending_action = pending
            return self._get_missing_information_response(entities, message)

        response = self._handle_doctor_availability(entities, message)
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
        }
        return response

    def process(self, messages, pending_action=None):
        self.pending_action = pending_action
        if not messages:
            return "Please send a message so I can help you."

        latest_message = self._get_latest_user_message(messages)
        if not latest_message.strip():
            return "I couldn't find a user message to process."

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

        has_doctor_context = (
            pending_action
            and pending_action.get("intent") == Intent.FIND_AVAILABLE_DOCTORS
        )
        if has_doctor_context:
            entities = dict(pending_action.get("entities", {}))
            follow_up_entities = self.nlu_engine.entity_extractor.extract(
                latest_message
            )
            for key in ("specialty", "date", "time_period", "facility_id"):
                if follow_up_entities.get(key) is not None:
                    entities[key] = follow_up_entities[key]

            if pending_action.get("status") == "completed":
                if self._is_next_available_question(latest_message):
                    return self._handle_next_available_doctor(entities, latest_message)

                # A newly detected availability request can start a fresh search.
                if Intent.FIND_AVAILABLE_DOCTORS in detected_intents:
                    return self._start_or_continue_doctor_request(
                        nlu_result.entities,
                        latest_message,
                    )

                # A specialty correction can reuse the current requested date.
                if follow_up_entities.get("specialty"):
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
