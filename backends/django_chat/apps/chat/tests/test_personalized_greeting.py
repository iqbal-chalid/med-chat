from django.test import SimpleTestCase

from apps.chat.coordination.coordinator import ConversationCoordinator


class PersonalizedGreetingTests(SimpleTestCase):
    def test_indonesian_greeting_uses_account_name_when_available(self):
        coordinator = ConversationCoordinator(user_name="Iqbal Chalid")

        response = coordinator._handle_greeting("halo")

        self.assertEqual(response, "Halo, Iqbal Chalid! Ada yang bisa saya bantu hari ini?")

    def test_indonesian_greeting_without_name_is_concise(self):
        coordinator = ConversationCoordinator()
        self.assertEqual(
            coordinator._handle_greeting("halo"),
            "Halo! Ada yang bisa saya bantu hari ini?",
        )

    def test_english_greeting_uses_account_name_when_available(self):
        coordinator = ConversationCoordinator(user_name="Iqbal Chalid")

        response = coordinator._handle_greeting("hello")

        self.assertIn("Hello, Iqbal Chalid!", response)

    def test_greeting_remains_unchanged_without_account_name(self):
        coordinator = ConversationCoordinator()

        self.assertEqual(
            coordinator._handle_greeting("hello"),
            coordinator.GREETING_RESPONSE_EN,
        )
