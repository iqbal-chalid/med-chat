from unittest import TestCase
from unittest.mock import Mock

from apps.chat.coordination.coordinator import ConversationCoordinator
from apps.chat.nlu.models import Intent, NLUResult
from apps.chat.nlu.rules import RuleBasedIntentDetector


class PharmacyIntentTests(TestCase):
    def test_indonesian_pharmacy_hours_is_detected(self):
        result = RuleBasedIntentDetector().detect("Apotek buka jam berapa?")
        self.assertEqual(result.intent, Intent.FIND_PHARMACY_HOURS)

    def test_english_pharmacy_hours_is_detected(self):
        result = RuleBasedIntentDetector().detect("What time does the pharmacy open?")
        self.assertEqual(result.intent, Intent.FIND_PHARMACY_HOURS)


class PharmacyContextSwitchingTests(TestCase):
    def setUp(self):
        self.nlu_engine = Mock()
        self.nlu_engine.entity_extractor.extract.return_value = {}
        self.coordinator = ConversationCoordinator(
            nlu_engine=self.nlu_engine,
            pharmacy_hours_service=Mock(return_value=[]),
        )

    def test_pharmacy_question_switches_from_doctor_context(self):
        self.nlu_engine.process.return_value = NLUResult(
            intent=Intent.FIND_PHARMACY_HOURS,
            confidence=0.95,
            entities={},
            requires_ai=False,
        )
        pending = {
            "intent": Intent.FIND_AVAILABLE_DOCTORS,
            "entities": {"specialty": "Cardiology", "date": "2026-12-21"},
            "status": "completed",
        }

        response = self.coordinator.process(
            [{"role": "user", "content": "Apotek buka jam berapa?"}],
            pending_action=pending,
        )

        self.assertIn("jam operasional apotek belum tersedia", response.lower())
        self.assertEqual(self.coordinator.pending_action["intent"], Intent.FIND_PHARMACY_HOURS)
        self.assertEqual(self.coordinator.pending_action["entities"], {})

    def test_pharmacy_follow_up_keeps_pharmacy_context(self):
        self.nlu_engine.process.return_value = NLUResult(
            intent=Intent.UNKNOWN,
            confidence=0.0,
            entities={},
            requires_ai=True,
        )
        pending = {
            "intent": Intent.FIND_PHARMACY_HOURS,
            "entities": {},
            "status": "active",
        }

        response = self.coordinator.process(
            [{"role": "user", "content": "Hari Minggu?"}],
            pending_action=pending,
        )

        self.assertIn("jam operasional apotek", response.lower())
        self.assertEqual(self.coordinator.pending_action["intent"], Intent.FIND_PHARMACY_HOURS)
    def test_doctor_question_switches_back_from_pharmacy_context(self):
        self.nlu_engine.process.return_value = NLUResult(
            intent=Intent.FIND_AVAILABLE_DOCTORS,
            confidence=0.95,
            entities={"specialty": "Cardiology", "date": "2026-12-21"},
            requires_ai=False,
        )
        self.coordinator.availability_service = Mock(return_value=[])
        pending = {
            "intent": Intent.FIND_PHARMACY_HOURS,
            "entities": {},
            "status": "active",
        }

        response = self.coordinator.process(
            [{"role": "user", "content": "Besok ada dokter jantung?"}],
            pending_action=pending,
        )

        self.assertIn("tidak ada dokter", response.lower())
        self.assertEqual(
            self.coordinator.pending_action["intent"],
            Intent.FIND_AVAILABLE_DOCTORS,
        )
        self.assertEqual(
            self.coordinator.pending_action["entities"]["specialty"],
            "Cardiology",
        )


class ContextRegressionTests(TestCase):
    def test_friday_follow_up_retains_cardiology_specialty(self):
        from datetime import date, time

        nlu_engine = Mock()
        nlu_engine.process.return_value = NLUResult(
            intent=Intent.FIND_AVAILABLE_DOCTORS,
            confidence=0.95,
            entities={"date": "2026-12-18"},
            requires_ai=False,
        )
        nlu_engine.entity_extractor.extract.return_value = {
            "specialty": None,
            "date": "2026-12-18",
            "time_period": None,
            "facility_id": None,
        }
        availability = Mock(return_value=[{
            "doctor_name": "dr. Test Cardiologist",
            "facility_name": "Test Hospital",
            "department": "Cardiology",
            "working_hours": {"start_time": "08:00", "end_time": "12:00"},
            "available_intervals": [{"start_time": "08:00", "end_time": "12:00"}],
        }])
        coordinator = ConversationCoordinator(
            nlu_engine=nlu_engine,
            availability_service=availability,
        )
        pending = {
            "intent": Intent.FIND_AVAILABLE_DOCTORS,
            "entities": {"specialty": "Cardiology", "date": "2026-12-17"},
            "status": "completed",
        }

        response = coordinator.process(
            [{"role": "user", "content": "Kalau Jumat?"}],
            pending_action=pending,
        )

        self.assertIn("Cardiology", response)
        availability.assert_called_once()
        self.assertEqual(availability.call_args.kwargs["specialty"], "Cardiology")
        self.assertEqual(availability.call_args.kwargs["scheduled_date"], date(2026, 12, 18))
        self.assertEqual(coordinator.pending_action["entities"]["specialty"], "Cardiology")

    def test_pharmacy_follow_up_not_overridden_by_false_doctor_classification(self):
        nlu_engine = Mock()
        nlu_engine.process.return_value = NLUResult(
            intent=Intent.FIND_AVAILABLE_DOCTORS,
            confidence=0.55,
            entities={},
            requires_ai=False,
        )
        nlu_engine.entity_extractor.extract.return_value = {
            "specialty": None,
            "date": None,
            "time_period": None,
            "facility_id": None,
        }
        coordinator = ConversationCoordinator(
            nlu_engine=nlu_engine, pharmacy_hours_service=Mock(return_value=[])
        )
        pending = {
            "intent": Intent.FIND_PHARMACY_HOURS,
            "entities": {},
            "status": "active",
        }

        response = coordinator.process(
            [{"role": "user", "content": "Kalau hari Minggu?"}],
            pending_action=pending,
        )

        self.assertIn("apotek", response.lower())
        self.assertEqual(
            coordinator.pending_action["intent"], Intent.FIND_PHARMACY_HOURS
        )


class PharmacyHoursResponseTests(TestCase):
    def test_multiple_pharmacies_are_formatted_for_requested_day(self):
        from datetime import date

        nlu_engine = Mock()
        nlu_engine.process.return_value = NLUResult(
            intent=Intent.FIND_PHARMACY_HOURS,
            confidence=1.0,
            entities={"date": "2026-12-20"},
            requires_ai=False,
        )
        pharmacies = [
            {
                "name": "Demo Apotek Harmoni",
                "address": "Tangerang",
                "phone": "021-555-0101",
                "is_closed": True,
                "opens_at": None,
                "closes_at": None,
            },
            {
                "name": "Demo Apotek Sehat Sentosa",
                "address": "Tangerang",
                "phone": "021-555-0102",
                "is_closed": False,
                "opens_at": "09:00",
                "closes_at": "17:00",
            },
        ]
        service = Mock(return_value=pharmacies)
        coordinator = ConversationCoordinator(
            nlu_engine=nlu_engine,
            pharmacy_hours_service=service,
        )

        response = coordinator.process([
            {"role": "user", "content": "Apotek buka jam berapa hari Minggu?"}
        ])

        self.assertIn("Demo Apotek Harmoni", response)
        self.assertIn("Demo Apotek Sehat Sentosa", response)
        self.assertIn("Tutup", response)
        self.assertIn("09:00 - 17:00", response)
        service.assert_called_once_with(requested_date=date(2026, 12, 20))

    def test_missing_pharmacy_configuration_returns_honest_message(self):
        nlu_engine = Mock()
        nlu_engine.process.return_value = NLUResult(
            intent=Intent.FIND_PHARMACY_HOURS,
            confidence=1.0,
            entities={},
            requires_ai=False,
        )
        coordinator = ConversationCoordinator(
            nlu_engine=nlu_engine,
            pharmacy_hours_service=Mock(return_value=[]),
        )
        response = coordinator.process([
            {"role": "user", "content": "Apotek buka jam berapa?"}
        ])
        self.assertIn("jam operasional apotek belum tersedia", response.lower())
