from datetime import date
from unittest import TestCase
from unittest.mock import Mock, call, patch

from apps.chat.coordination.coordinator import ConversationCoordinator
from apps.chat.nlu.models import Intent, NLUResult


class ConversationCoordinatorNextAvailableTests(TestCase):
    def setUp(self):
        self.nlu_engine = Mock()
        self.nlu_engine.entity_extractor.extract.return_value = {}
        self.nlu_engine.process.return_value = NLUResult(
            intent=Intent.UNKNOWN,
            confidence=0.0,
            entities={},
            requires_ai=True,
        )
        self.responder_factory = Mock()
        self.availability_service = Mock()
        self.coordinator = ConversationCoordinator(
            nlu_engine=self.nlu_engine,
            responder_factory=self.responder_factory,
            availability_service=self.availability_service,
        )

    @patch("apps.chat.coordination.coordinator.timezone.localdate")
    def test_next_available_search_returns_earliest_future_date(self, localdate):
        localdate.return_value = date(2026, 12, 16)
        doctor = {
            "doctor_name": "dr. Example",
            "facility_name": "Klinik Example",
            "department": "Cardiology",
            "working_hours": {
                "start_time": "08:00:00",
                "end_time": "12:00:00",
            },
            "available_intervals": [{"start_time": "08:00:00", "end_time": "12:00:00"}],
        }
        self.availability_service.side_effect = [[], [doctor]]
        pending_action = {
            "intent": Intent.FIND_AVAILABLE_DOCTORS,
            "entities": {
                "specialty": "Cardiology",
                "date": "2026-12-18",
                "last_searched_date": "2026-12-18",
                "facility_id": None,
            },
            "awaiting": None,
            "status": "completed",
        }
        messages = [
            {"role": "user", "content": "kapan adanya?"},
        ]

        response = self.coordinator.process(messages, pending_action=pending_action)

        self.assertIn("2026-12-20", response)
        self.assertIn("dr. Example", response)
        self.assertEqual(self.availability_service.call_count, 2)
        self.assertEqual(
            self.availability_service.call_args_list,
            [
                call(
                    scheduled_date=date(2026, 12, 19),
                    specialty="Cardiology",
                    facility_id=None,
                ),
                call(
                    scheduled_date=date(2026, 12, 20),
                    specialty="Cardiology",
                    facility_id=None,
                ),
            ],
        )
        self.assertEqual(self.coordinator.pending_action["status"], "completed")
        self.assertEqual(
            self.coordinator.pending_action["entities"]["last_searched_date"],
            "2026-12-20",
        )

    @patch("apps.chat.coordination.coordinator.timezone.localdate")
    def test_next_available_search_reports_when_no_future_schedule_exists(
        self, localdate
    ):
        localdate.return_value = date(2026, 12, 16)
        self.availability_service.return_value = []
        response = self.coordinator._handle_next_available_doctor(
            {
                "specialty": "Cardiology",
                "date": "2026-12-18",
                "last_searched_date": "2026-12-18",
            },
            "kapan adanya?",
        )

        self.assertIn("dalam 90 hari ke depan", response)
        self.assertEqual(
            self.availability_service.call_count,
            self.coordinator.NEXT_AVAILABILITY_SEARCH_DAYS,
        )

    @patch("apps.chat.coordination.coordinator.timezone.localdate")
    def test_date_only_doctor_request_does_not_require_time_period(self, localdate):
        localdate.return_value = date(2026, 12, 16)
        doctor = {
            "doctor_name": "dr. Example",
            "facility_name": "Klinik Example",
            "department": "Cardiology",
            "working_hours": {},
            "available_intervals": [{"start_time": "08:00:00", "end_time": "12:00:00"}],
        }
        self.availability_service.return_value = [doctor]
        response = self.coordinator._start_or_continue_doctor_request(
            {"specialty": "Cardiology", "date": "2026-12-18"},
            "hari Jumat ini",
        )

        self.assertIn("2026-12-18", response)
        self.assertNotIn("periode", response.lower())
        self.assertEqual(self.availability_service.call_count, 1)
