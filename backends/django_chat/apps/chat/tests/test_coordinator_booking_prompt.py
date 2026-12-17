from unittest import TestCase
from unittest.mock import Mock

from apps.chat.coordination.coordinator import ConversationCoordinator


class ConversationCoordinatorBookingPromptTests(TestCase):
    def setUp(self):
        self.nlu_engine = Mock()
        self.coordinator = ConversationCoordinator(nlu_engine=self.nlu_engine)

    def test_indonesian_booking_request_returns_compact_booking_action(self):
        response = self.coordinator.process(
            [{"role": "user", "content": "saya mau booking"}]
        )

        self.assertEqual(
            response,
            "Anda dapat melakukan booking dengan mengklik button dibawah.\n\n"
            "[[MEDCHAT_BOOKING_BUTTON]]",
        )
        self.nlu_engine.process.assert_not_called()

    def test_english_booking_request_returns_compact_booking_action(self):
        response = self.coordinator.process(
            [{"role": "user", "content": "I want to book an appointment"}]
        )

        self.assertEqual(
            response,
            "You can book an appointment by clicking the button below.\n\n"
            "[[MEDCHAT_BOOKING_BUTTON]]",
        )
        self.nlu_engine.process.assert_not_called()

    def test_booking_request_clears_existing_pending_action(self):
        pending_action = {"intent": "FIND_AVAILABLE_DOCTORS", "status": "active"}
        self.coordinator.process(
            [{"role": "user", "content": "saya mau booking"}],
            pending_action=pending_action,
        )

        self.assertIsNone(self.coordinator.pending_action)


class ConversationCoordinatorCancellationPromptTests(TestCase):
    def setUp(self):
        self.nlu_engine = Mock()
        self.coordinator = ConversationCoordinator(nlu_engine=self.nlu_engine)

    def test_indonesian_cancellation_request_returns_compact_options_action(self):
        response = self.coordinator.process(
            [{"role": "user", "content": "saya mau cancel appointment"}]
        )

        self.assertEqual(
            response,
            "Berikut jadwal appointment Anda yang masih aktif. "
            "Pilih jadwal yang ingin dibatalkan.\n\n"
            "[[MEDCHAT_CANCEL_APPOINTMENTS]]",
        )
        self.nlu_engine.process.assert_not_called()

    def test_indonesian_mau_saya_batalkan_is_recognized_as_cancellation(self):
        response = self.coordinator.process(
            [{"role": "user", "content": "mau saya batalkan"}]
        )

        self.assertEqual(
            response,
            "Berikut jadwal appointment Anda yang masih aktif. "
            "Pilih jadwal yang ingin dibatalkan.\n\n"
            "[[MEDCHAT_CANCEL_APPOINTMENTS]]",
        )
        self.nlu_engine.process.assert_not_called()

    def test_indonesian_saya_mau_batalkan_is_recognized_as_cancellation(self):
        response = self.coordinator.process(
            [{"role": "user", "content": "saya mau batalkan"}]
        )

        self.assertIn("[[MEDCHAT_CANCEL_APPOINTMENTS]]", response)
        self.nlu_engine.process.assert_not_called()

    def test_english_cancellation_request_returns_compact_options_action(self):
        response = self.coordinator.process(
            [{"role": "user", "content": "I want to cancel my appointment"}]
        )

        self.assertEqual(
            response,
            "Here are your active appointments. "
            "Choose the appointment you want to cancel.\n\n"
            "[[MEDCHAT_CANCEL_APPOINTMENTS]]",
        )
        self.nlu_engine.process.assert_not_called()
