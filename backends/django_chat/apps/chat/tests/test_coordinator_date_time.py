from datetime import datetime
from unittest import TestCase
from unittest.mock import Mock

from apps.chat.coordination.coordinator import ConversationCoordinator


class ConversationCoordinatorDateTimeTests(TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 17, 9, 26, 0)
        self.coordinator = ConversationCoordinator(now_provider=Mock(return_value=self.now))

    def test_indonesian_date_response_includes_human_and_iso_formats(self):
        response = self.coordinator._handle_date_time("Sekarang tanggal berapa?")

        self.assertIn("Kamis, 17 Desember 2026", response)
        self.assertIn("Tanggal (YYYY-MM-DD): 2026-12-17", response)
        self.assertIn("09:26:00", response)

    def test_english_date_response_includes_human_and_iso_formats(self):
        response = self.coordinator._handle_date_time("What is the current date?")

        self.assertIn("Thursday, December 17, 2026", response)
        self.assertIn("Date (YYYY-MM-DD): 2026-12-17", response)
        self.assertIn("09:26:00", response)
