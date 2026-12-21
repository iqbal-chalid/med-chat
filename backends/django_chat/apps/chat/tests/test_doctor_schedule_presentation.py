from datetime import date
from unittest import TestCase
from unittest.mock import Mock, patch

from apps.chat.coordination.coordinator import ConversationCoordinator
from apps.chat.nlu.models import Intent, NLUResult


class DoctorSchedulePresentationTests(TestCase):
    @patch("apps.chat.coordination.coordinator.timezone.localdate")
    def test_schedule_includes_small_doctor_photo_markdown(self, localdate):
        localdate.return_value = date(2026, 12, 17)
        doctor = self._doctor(1, "dr. Farhan Hidayat")
        doctor["doctor_photo_url"] = "/media/doctors/doctor_01.jpg"
        coordinator = ConversationCoordinator(
            availability_service=Mock(return_value=[doctor])
        )

        response = coordinator._handle_doctor_availability(
            {
                "specialty": "General Practice",
                "specialty_label": "dokter umum",
                "date": "2026-12-18",
                "date_range": None,
                "facility_id": None,
                "response_language": "id",
            },
            "besok ada dokter umum?",
        )

        self.assertIn(
            "![dr. Farhan Hidayat](/media/doctors/doctor_01.jpg) **dr. Farhan Hidayat**",
            response,
        )
        self.assertIn("  - 08:00–12:00", response)

    def _doctor(
        self,
        doctor_id,
        name,
        facility_id=1,
        facility_name="Klinik Pratama Harmoni",
        start="08:00:00",
        end="12:00:00",
    ):
        return {
            "doctor_id": doctor_id,
            "doctor_name": name,
            "facility_id": facility_id,
            "facility_name": facility_name,
            "department": "General Practice",
            "working_hours": {"start_time": start, "end_time": end},
            "available_intervals": [{"start_time": start, "end_time": end}],
        }

    @patch("apps.chat.coordination.coordinator.timezone.localdate")
    def test_specific_date_uses_polite_ack_and_compact_clinic_heading(self, localdate):
        localdate.return_value = date(2026, 12, 17)
        doctors = [
            self._doctor(1, "dr. Farhan Hidayat"),
            self._doctor(2, "dr. Nadia Permata", start="14:00:00", end="19:00:00"),
        ]
        coordinator = ConversationCoordinator(
            availability_service=Mock(return_value=doctors)
        )

        response = coordinator._handle_doctor_availability(
            {
                "specialty": "General Practice",
                "specialty_label": "dokter umum",
                "date": "2026-12-18",
                "date_range": None,
                "facility_id": None,
                "response_language": "id",
            },
            "untuk besok gimana?",
        )

        self.assertIn("Untuk besok, ada dokter umum.", response)
        self.assertIn(
            "Jadwal untuk **Jumat, 18 Desember 2026** di **Klinik Pratama Harmoni**:",
            response,
        )
        self.assertIn("![dr. Farhan Hidayat](medchat-avatar://doctor) **dr. Farhan Hidayat**", response)
        self.assertIn("  - 08:00–12:00", response)
        self.assertIn("![dr. Nadia Permata](medchat-avatar://doctor) **dr. Nadia Permata**", response)
        self.assertIn("  - 14:00–19:00", response)
        self.assertNotIn("Department", response)
        self.assertNotIn("Working hours", response)
        self.assertNotIn("Waktu tersedia", response)
        self.assertEqual(response.count("Klinik Pratama Harmoni"), 1)

    @patch("apps.chat.coordination.coordinator.timezone.localdate")
    def test_next_week_shows_nearest_day_and_lists_other_available_days(
        self, localdate
    ):
        localdate.return_value = date(2026, 12, 17)
        monday_doctor = self._doctor(1, "dr. Farhan Hidayat")
        wednesday_doctor = self._doctor(
            2, "dr. Nadia Permata", start="14:00:00", end="19:00:00"
        )
        availability = Mock(
            side_effect=[
                [monday_doctor],
                [],
                [wednesday_doctor],
                [],
                [],
                [],
                [],
            ]
        )
        coordinator = ConversationCoordinator(availability_service=availability)

        response = coordinator._handle_doctor_availability(
            {
                "specialty": "General Practice",
                "specialty_label": "dokter umum",
                "date": None,
                "date_range": {
                    "start_date": "2026-12-21",
                    "end_date": "2026-12-27",
                    "label": "minggu depan",
                },
                "facility_id": None,
                "response_language": "id",
            },
            "minggu depan",
        )

        self.assertIn(
            "**Senin, 21 Desember 2026** di **Klinik Pratama Harmoni**", response
        )
        self.assertIn("![dr. Farhan Hidayat](medchat-avatar://doctor) **dr. Farhan Hidayat**", response)
        self.assertIn("  - 08:00–12:00", response)
        self.assertIn("Hari lainnya yang tersedia minggu depan:", response)
        self.assertIn("Rabu, 23 Desember 2026", response)
        self.assertNotIn("dr. Nadia Permata", response)
        self.assertEqual(availability.call_count, 7)

    @patch("apps.chat.coordination.coordinator.timezone.localdate")
    def test_next_month_searches_full_january_and_uses_month_label(self, localdate):
        localdate.return_value = date(2026, 12, 17)
        first_doctor = self._doctor(1, "dr. Farhan Hidayat")
        later_doctor = self._doctor(
            2, "dr. Nadia Permata", start="14:00:00", end="19:00:00"
        )

        def availability_for_day(*, scheduled_date, specialty, facility_id):
            self.assertEqual(specialty, "General Practice")
            self.assertEqual(facility_id, 7)
            if scheduled_date == date(2027, 1, 4):
                return [first_doctor]
            if scheduled_date == date(2027, 1, 6):
                return [later_doctor]
            return []

        availability = Mock(side_effect=availability_for_day)
        coordinator = ConversationCoordinator(availability_service=availability)
        response = coordinator._handle_doctor_availability(
            {
                "specialty": "General Practice",
                "specialty_label": "dokter umum",
                "date": None,
                "date_range": {
                    "start_date": "2027-01-01",
                    "end_date": "2027-01-31",
                    "label": "bulan depan",
                },
                "facility_id": 7,
                "facility_name": "Klinik Pratama Harmoni",
                "response_language": "id",
            },
            "untuk bulan depan",
        )

        self.assertIn("Untuk bulan depan, jadwal dokter umum terdekat", response)
        self.assertIn(
            "**Senin, 4 Januari 2027** di **Klinik Pratama Harmoni**", response
        )
        self.assertIn("Hari lainnya yang tersedia bulan depan:", response)
        self.assertIn("Rabu, 6 Januari 2027", response)
        self.assertEqual(availability.call_count, 31)
        searched_dates = [
            call.kwargs["scheduled_date"] for call in availability.call_args_list
        ]
        self.assertEqual(searched_dates[0], date(2027, 1, 1))
        self.assertEqual(searched_dates[-1], date(2027, 1, 31))
        self.assertTrue(
            all(value.month == 1 and value.year == 2027 for value in searched_dates)
        )

    @patch("apps.chat.coordination.coordinator.timezone.localdate")
    def test_month_range_follow_up_overrides_previous_week_even_if_nlu_says_next_available(
        self, localdate
    ):
        from apps.chat.nlu.entity_extractors import EntityExtractor
        from types import SimpleNamespace

        localdate.return_value = date(2026, 12, 17)
        extractor = EntityExtractor(today_provider=lambda: date(2026, 12, 17))
        month_range = extractor.extract_date_range("untuk bulan depan")
        first_doctor = self._doctor(
            1,
            "dr. Farhan Hidayat",
            facility_id=7,
            facility_name="Klinik Pratama Harmoni",
        )

        def availability_for_day(*, scheduled_date, specialty, facility_id):
            self.assertEqual(specialty, "General Practice")
            self.assertEqual(facility_id, 7)
            return [first_doctor] if scheduled_date == date(2027, 1, 4) else []

        nlu_engine = Mock()
        nlu_engine.entity_extractor = extractor
        nlu_engine.process.return_value = NLUResult(
            intent=Intent.FIND_NEXT_AVAILABLE_DOCTOR,
            confidence=0.99,
            entities=extractor.extract("untuk bulan depan"),
            requires_ai=False,
        )
        availability = Mock(side_effect=availability_for_day)
        coordinator = ConversationCoordinator(
            nlu_engine=nlu_engine,
            availability_service=availability,
        )
        pending_action = {
            "intent": Intent.FIND_AVAILABLE_DOCTORS,
            "entities": {
                "specialty": "General Practice",
                "specialty_label": "dokter umum",
                "date": None,
                "date_range": {
                    "start_date": "2026-12-21",
                    "end_date": "2026-12-27",
                    "label": "minggu depan",
                },
                "facility_id": 7,
                "facility_name": "Klinik Pratama Harmoni",
                "response_language": "id",
            },
            "awaiting": None,
            "status": "completed",
        }

        response = coordinator.process(
            [{"role": "user", "content": "untuk bulan depan"}],
            pending_action=pending_action,
        )

        self.assertIn("Untuk bulan depan", response)
        self.assertIn("Januari 2027", response)
        self.assertNotIn("minggu depan", response)
        self.assertEqual(availability.call_count, 31)
        self.assertEqual(
            availability.call_args_list[0].kwargs["scheduled_date"], date(2027, 1, 1)
        )
        self.assertEqual(
            availability.call_args_list[-1].kwargs["scheduled_date"], date(2027, 1, 31)
        )

    @patch("apps.chat.coordination.coordinator.timezone.localdate")
    def test_multiple_clinics_require_numbered_selection(self, localdate):
        localdate.return_value = date(2026, 12, 17)
        first = self._doctor(
            1, "dr. Farhan Hidayat", facility_id=1, facility_name="Klinik Harmoni"
        )
        second = self._doctor(
            2,
            "dr. Nadia Permata",
            facility_id=2,
            facility_name="Klinik Sehat",
            start="14:00:00",
            end="19:00:00",
        )
        availability = Mock(side_effect=[[first, second], [second]])
        coordinator = ConversationCoordinator(availability_service=availability)
        entities = {
            "specialty": "General Practice",
            "specialty_label": "dokter umum",
            "date": "2026-12-18",
            "date_range": None,
            "facility_id": None,
            "response_language": "id",
        }

        prompt = coordinator._handle_doctor_availability(
            entities, "besok ada dokter umum?"
        )
        self.assertIn("1. **Klinik Harmoni**", prompt)
        self.assertIn("2. **Klinik Sehat**", prompt)
        self.assertEqual(coordinator.pending_action["awaiting"], "clinic")

        response = coordinator._handle_clinic_selection(coordinator.pending_action, "2")
        self.assertIn(
            "Jadwal untuk **Jumat, 18 Desember 2026** di **Klinik Sehat**:", response
        )
        self.assertIn("dr. Nadia Permata", response)
        self.assertNotIn("dr. Farhan Hidayat", response)
        self.assertEqual(coordinator.pending_action["status"], "completed")
        self.assertEqual(availability.call_args_list[-1].kwargs["facility_id"], 2)


class ClinicSelectionBeforeDateTests(TestCase):
    def setUp(self):
        from apps.chat.nlu.engine import NLUEngine
        from apps.chat.nlu.entity_extractors import EntityExtractor
        from apps.chat.nlu.rules import RuleBasedIntentDetector
        from datetime import date

        self.today = date(2026, 12, 17)
        self.engine = NLUEngine(
            intent_detector=RuleBasedIntentDetector(),
            entity_extractor=EntityExtractor(today_provider=lambda: self.today),
            ml_predictor=Mock(
                return_value={
                    "intent": "UNKNOWN",
                    "confidence": 0.0,
                    "probabilities": {},
                }
            ),
        )

    def test_multiple_clinics_are_offered_before_asking_for_date(self):
        availability = Mock(
            return_value=[
                {
                    "doctor_name": "dr. Nadia Permata",
                    "facility_id": 2,
                    "facility_name": "Klinik Sehat",
                    "available_intervals": [
                        {"start_time": "14:00:00", "end_time": "19:00:00"}
                    ],
                }
            ]
        )
        coordinator = ConversationCoordinator(
            nlu_engine=self.engine,
            availability_service=availability,
            facility_directory_service=Mock(
                return_value=[
                    {"facility_id": 1, "facility_name": "Klinik Harmoni"},
                    {"facility_id": 2, "facility_name": "Klinik Sehat"},
                ]
            ),
        )

        prompt = coordinator.process(
            [
                {"role": "user", "content": "saya mau ke dokter umum"},
            ]
        )
        self.assertIn("Untuk dokter umum, tersedia beberapa klinik:", prompt)
        self.assertIn("1. **Klinik Harmoni**", prompt)
        self.assertIn("2. **Klinik Sehat**", prompt)
        self.assertEqual(coordinator.pending_action["awaiting"], "clinic")
        availability.assert_not_called()

        selection_response = coordinator.process(
            [{"role": "user", "content": "2"}],
            pending_action=coordinator.pending_action,
        )
        self.assertEqual(
            selection_response,
            "Baik, Anda memilih Klinik Sehat. Untuk tanggal kapan Anda ingin mencari dokter tersebut?",
        )
        self.assertEqual(coordinator.pending_action["awaiting"], ["date"])
        self.assertEqual(coordinator.pending_action["entities"]["facility_id"], 2)
        availability.assert_not_called()

        schedule_response = coordinator.process(
            [{"role": "user", "content": "untuk besok"}],
            pending_action=coordinator.pending_action,
        )
        self.assertIn(
            "Jadwal untuk **Jumat, 18 Desember 2026** di **Klinik Sehat**:",
            schedule_response,
        )
        self.assertIn("![dr. Nadia Permata](medchat-avatar://doctor) **dr. Nadia Permata**", schedule_response)
        self.assertIn("  - 14:00–19:00", schedule_response)
        availability.assert_called_once_with(
            scheduled_date=date(2026, 12, 18),
            specialty="General Practice",
            facility_id=2,
        )

    def test_single_clinic_is_selected_automatically(self):
        coordinator = ConversationCoordinator(
            nlu_engine=self.engine,
            facility_directory_service=Mock(
                return_value=[
                    {"facility_id": 7, "facility_name": "Klinik Pratama Harmoni"},
                ]
            ),
        )

        response = coordinator.process(
            [
                {"role": "user", "content": "saya mau ke dokter umum"},
            ]
        )

        self.assertEqual(
            response,
            "Untuk dokter umum, tersedia di Klinik Pratama Harmoni. Untuk tanggal kapan Anda ingin mencari dokter tersebut?",
        )
        self.assertEqual(coordinator.pending_action["entities"]["facility_id"], 7)
        self.assertEqual(
            coordinator.pending_action["entities"]["clinic_selection_source"],
            "automatic",
        )
