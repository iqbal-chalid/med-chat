from datetime import date

from django.utils import timezone

from apps.chat.nlu.engine import NLUEngine
from apps.chat.nlu.models import Intent
from apps.chat.responders import get_responder
from apps.healthcare.services import get_available_doctors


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

    def __init__(
        self,
        nlu_engine=None,
        responder_factory=None,
        availability_service=None,
        now_provider=None,
    ):
        self.nlu_engine = nlu_engine or NLUEngine()
        self.responder_factory = responder_factory or get_responder
        self.availability_service = availability_service or get_available_doctors
        self.now_provider = now_provider or timezone.localtime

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
            "dokter",
            "tanggal",
            "hari ini",
            "besok",
            "jam berapa",
            "tersedia",
            "jadwal",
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
                f"{current_date.strftime('%d-%m-%Y')}. "
                f"Waktu saat ini {current_time.strftime('%H:%M:%S')}."
            )

        return (
            f"Today is {current_date.strftime('%A, %B %d, %Y')}. "
            f"The current time is {current_time.strftime('%H:%M:%S')}."
        )

    def _handle_doctor_availability(self, entities, message):
        specialty = entities.get("specialty")
        requested_date = entities.get("date")
        facility_id = entities.get("facility_id")

        is_indonesian = self._is_indonesian(message)

        if not specialty:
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

        if not requested_date:
            if is_indonesian:
                return "Untuk tanggal berapa Anda ingin mencari dokter?"

            return "Which date would you like me to check?"

        try:
            scheduled_date = date.fromisoformat(requested_date)

        except (TypeError, ValueError):
            if is_indonesian:
                return (
                    "Saya belum dapat memahami tanggal yang dimaksud. "
                    "Bisa disebutkan kembali tanggalnya?"
                )

            return "I couldn't understand the requested date. " "Could you clarify it?"

        local_today = timezone.localdate()

        if scheduled_date < local_today:
            if is_indonesian:
                return (
                    "Saya hanya dapat memeriksa jadwal dokter "
                    "untuk hari ini atau tanggal mendatang."
                )

            return "I can only check doctor schedules " "for today or a future date."

        available_doctors = self.availability_service(
            scheduled_date=scheduled_date,
            specialty=specialty,
            facility_id=facility_id,
        )

        if not available_doctors:
            if is_indonesian:
                return (
                    f"Maaf, tidak ditemukan dokter {specialty} "
                    f"yang tersedia pada {scheduled_date.isoformat()}."
                )

            return (
                f"Sorry, no available {specialty} doctors "
                f"were found for {scheduled_date.isoformat()}."
            )

        return self._format_doctor_results(
            available_doctors,
            scheduled_date,
            specialty,
            is_indonesian,
        )

    @staticmethod
    def _format_doctor_results(
        doctors,
        scheduled_date,
        specialty,
        is_indonesian,
    ):
        if is_indonesian:
            lines = [
                f"Berikut dokter {specialty} yang tersedia "
                f"pada {scheduled_date.isoformat()}:"
            ]
        else:
            lines = [
                f"Here are the available {specialty} doctors "
                f"for {scheduled_date.isoformat()}:"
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
                        f"    {interval['start_time']} - " f"{interval['end_time']}"
                    )

        return "\n".join(lines)

    def process(self, messages):
        if not messages:
            return "Please send a message so I can help you."

        latest_message = self._get_latest_user_message(messages)

        if not latest_message.strip():
            return "I couldn't find a user message to process."

        nlu_result = self.nlu_engine.process(latest_message)

        if nlu_result.intent == Intent.GREETING:
            return self._handle_greeting(latest_message)

        if nlu_result.intent == Intent.DATE_TIME:
            return self._handle_date_time(latest_message)

        if nlu_result.intent == Intent.FIND_AVAILABLE_DOCTORS:
            return self._handle_doctor_availability(
                nlu_result.entities,
                latest_message,
            )

        responder = self.responder_factory()

        return responder.generate_response(messages)
