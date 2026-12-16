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
            "Anda ingin bertemu dokter apa? Contohnya dokter umum, jantung, anak, atau kulit.",
        )
        self.assertNotIn("spesialis", response.lower())

    def test_ada_without_doctor_does_not_become_doctor_availability(self):
        detector = RuleBasedIntentDetector()
        result = detector.detect("apakah klinik ada layanan lain?")

        self.assertEqual(result.intent, Intent.UNKNOWN)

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
        self.assertIn("2026-12-17", response)
