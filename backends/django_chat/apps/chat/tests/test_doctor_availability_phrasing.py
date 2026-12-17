from datetime import date
from unittest import TestCase
from unittest.mock import Mock, patch

from apps.chat.coordination.coordinator import ConversationCoordinator
from apps.chat.nlu.engine import NLUEngine
from apps.chat.nlu.entity_extractors import EntityExtractor
from apps.chat.nlu.models import Intent
from apps.chat.nlu.rules import RuleBasedIntentDetector


class DoctorAvailabilityPhrasingTests(TestCase):
    def setUp(self):
        self.today = date(2026, 12, 16)
        self.engine = NLUEngine(
            intent_detector=RuleBasedIntentDetector(),
            entity_extractor=EntityExtractor(today_provider=lambda: self.today),
            # This should not be called for the deterministic Indonesian phrases.
            ml_predictor=Mock(side_effect=AssertionError("ML fallback was called")),
        )

    def test_indonesian_ada_dokter_umum_besok_is_availability(self):
        result = self.engine.process("besok ada dokter umum?")

        self.assertEqual(result.intent, Intent.FIND_AVAILABLE_DOCTORS)
        self.assertEqual(result.entities["specialty"], "General Practice")
        self.assertEqual(result.entities["date"], "2026-12-17")
        self.assertFalse(result.requires_ai)

    def test_saya_mau_ke_dokter_umum_hari_ini_is_availability_request(self):
        result = self.engine.process("saya mau ke dokter umum hari ini")

        self.assertEqual(result.intent, Intent.FIND_AVAILABLE_DOCTORS)
        self.assertEqual(result.entities["specialty"], "General Practice")
        self.assertEqual(result.entities["date"], "2026-12-16")
        self.assertFalse(result.requires_ai)

    def test_saya_mau_ke_dokter_umum_minggu_depan_extracts_week_range(self):
        result = self.engine.process("saya mau ke dokter umum minggu depan")

        self.assertEqual(result.intent, Intent.FIND_AVAILABLE_DOCTORS)
        self.assertEqual(result.entities["specialty"], "General Practice")
        self.assertIsNone(result.entities["date"])
        self.assertEqual(
            result.entities["date_range"],
            {
                "start_date": "2026-12-21",
                "end_date": "2026-12-27",
                "label": "minggu depan",
            },
        )
        self.assertFalse(result.requires_ai)

    def test_saya_mau_ke_dokter_umum_without_date_is_availability_request(self):
        result = self.engine.process("saya mau ke dokter umum")

        self.assertEqual(result.intent, Intent.FIND_AVAILABLE_DOCTORS)
        self.assertEqual(result.entities["specialty"], "General Practice")
        self.assertIsNone(result.entities["date"])
        self.assertFalse(result.requires_ai)

    def test_bisa_ketemu_dokter_besok_asks_type_of_doctor(self):
        result = self.engine.process("bisa ketemu dokter besok?")

        self.assertEqual(result.intent, Intent.FIND_AVAILABLE_DOCTORS)
        self.assertIsNone(result.entities["specialty"])
        self.assertEqual(result.entities["date"], "2026-12-17")

        coordinator = ConversationCoordinator(nlu_engine=self.engine)
        response = coordinator._get_missing_information_response(
            result.entities, "bisa ketemu dokter besok?"
        )
        self.assertEqual(
            response,
            "Anda ingin bertemu dokter umum atau spesialis?",
        )

    def test_specialty_label_preserves_indonesian_user_wording(self):
        result = self.engine.process("besok ada dokter jantung?")

        self.assertEqual(result.entities["specialty"], "Cardiology")
        self.assertEqual(result.entities["specialty_label"], "dokter jantung")

    def test_next_available_question_has_dedicated_intent(self):
        result = self.engine.process("jadi dokter jantung adanya kapan?")

        self.assertEqual(result.intent, Intent.FIND_NEXT_AVAILABLE_DOCTOR)
        self.assertEqual(result.entities["specialty"], "Cardiology")
        self.assertEqual(result.entities["specialty_label"], "dokter jantung")
        self.assertFalse(result.requires_ai)

    def test_ada_without_doctor_does_not_become_doctor_availability(self):
        detector = RuleBasedIntentDetector()
        result = detector.detect("apakah klinik ada layanan lain?")

        self.assertEqual(result.intent, Intent.UNKNOWN)

    @patch("apps.chat.coordination.coordinator.timezone.localdate")
    def test_doctor_request_after_greeting_is_not_classified_as_greeting(self, localdate):
        localdate.return_value = self.today
        doctor = {
            "doctor_name": "dr. Farhan Hidayat",
            "facility_name": "Klinik Pratama Harmoni",
            "department": "General Practice",
            "working_hours": {"start_time": "08:00:00", "end_time": "12:00:00"},
            "available_intervals": [
                {"start_time": "08:00:00", "end_time": "12:00:00"}
            ],
        }
        availability_service = Mock(return_value=[doctor])
        coordinator = ConversationCoordinator(
            nlu_engine=self.engine,
            availability_service=availability_service,
        )

        response = coordinator.process([
            {"role": "user", "content": "Halo"},
            {"role": "assistant", "content": coordinator.GREETING_RESPONSE_ID},
            {"role": "user", "content": "saya mau ke dokter umum hari ini"},
        ])

        availability_service.assert_called_once_with(
            scheduled_date=self.today,
            specialty="General Practice",
            facility_id=None,
        )
        self.assertIn("dr. Farhan Hidayat", response)

    def test_doctor_request_without_date_after_greeting_asks_for_date(self):
        coordinator = ConversationCoordinator(
            nlu_engine=self.engine,
            facility_directory_service=Mock(return_value=[{
                "facility_id": 1,
                "facility_name": "Klinik Pratama Harmoni",
            }]),
        )

        response = coordinator.process([
            {"role": "user", "content": "Halo"},
            {"role": "assistant", "content": coordinator.GREETING_RESPONSE_ID},
            {"role": "user", "content": "saya mau ke dokter umum"},
        ])

        self.assertEqual(
            response,
            "Untuk dokter umum, tersedia di Klinik Pratama Harmoni. Untuk tanggal kapan Anda ingin mencari dokter tersebut?",
        )

    @patch("apps.chat.coordination.coordinator.timezone.localdate")
    def test_ada_dokter_umum_besok_queries_schedule_immediately(self, localdate):
        localdate.return_value = self.today
        doctor = {
            "doctor_name": "dr. Farhan Hidayat",
            "facility_name": "Klinik Pratama Harmoni",
            "department": "General Practice",
            "working_hours": {
                "start_time": "08:00:00",
                "end_time": "12:00:00",
            },
            "available_intervals": [
                {"start_time": "08:00:00", "end_time": "12:00:00"}
            ],
        }
        availability_service = Mock(return_value=[doctor])
        coordinator = ConversationCoordinator(
            nlu_engine=self.engine,
            availability_service=availability_service,
        )

        response = coordinator.process(
            [{"role": "user", "content": "besok ada dokter umum?"}]
        )

        availability_service.assert_called_once_with(
            scheduled_date=self.today.replace(day=17),
            specialty="General Practice",
            facility_id=None,
        )
        self.assertIn("dr. Farhan Hidayat", response)
        self.assertIn("17 Desember 2026", response)


class DoctorAvailabilityResponseFormattingTests(TestCase):
    @patch("apps.chat.coordination.coordinator.timezone.localdate")
    def test_no_availability_uses_natural_indonesian_date_and_specialty(self, localdate):
        requested_date = date(2026, 12, 18)
        localdate.return_value = date(2026, 12, 17)
        coordinator = ConversationCoordinator(
            availability_service=Mock(return_value=[]),
        )

        response = coordinator._handle_doctor_availability(
            {
                "specialty": "Cardiology",
                "specialty_label": "dokter jantung",
                "date": requested_date.isoformat(),
                "time_period": None,
                "facility_id": None,
            },
            "dokter jantung besok ada?",
        )

        self.assertEqual(
            response,
            "Maaf, untuk tanggal 18 Desember 2026, tidak ada dokter jantung yang tersedia.",
        )
