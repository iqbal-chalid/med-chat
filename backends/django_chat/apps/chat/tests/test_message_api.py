from datetime import timedelta
from unittest.mock import patch

from django.urls import reverse
from django.utils import timezone

from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import Account
from apps.chat.models import Conversation, Message


class MessageAPITests(APITestCase):

    def setUp(self):
        # Create two independent accounts.
        self.account_a = Account.objects.create()
        self.account_b = Account.objects.create()

        # Create one conversation for each account.
        self.conversation_a = Conversation.objects.create(
            account=self.account_a,
            title="Account A conversation",
        )

        self.conversation_b = Conversation.objects.create(
            account=self.account_b,
            title="Account B conversation",
        )

        # Create a message for each conversation.
        self.message_a = Message.objects.create(
            conversation=self.conversation_a,
            role=Message.Role.USER,
            content="Message belonging to Account A",
        )

        self.message_b = Message.objects.create(
            conversation=self.conversation_b,
            role=Message.Role.USER,
            content="Message belonging to Account B",
        )

        self.list_url = reverse(
            "message-list-create",
            kwargs={"conversation_id": self.conversation_a.id},
        )

        # Authenticate as Account A.
        self.client.force_authenticate(user=self.account_a)

    def test_list_own_messages(self):
        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(
            str(response.data[0]["id"]),
            str(self.message_a.id),
        )

    def test_cannot_list_another_accounts_messages(self):
        url = reverse(
            "message-list-create",
            kwargs={"conversation_id": self.conversation_b.id},
        )

        response = self.client.get(url)

        # The endpoint exists, but the filtered queryset is empty.
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, [])

    @patch("apps.chat.views.get_responder")
    def test_create_message_in_own_conversation(self, mock_get_responder):
        mock_responder = mock_get_responder.return_value
        mock_responder.generate_response.return_value = "Test AI response"

        response = self.client.post(
            self.list_url,
            {
                "role": "USER",
                "content": "A new message from Account A",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        message = Message.objects.get(id=response.data["id"])

        self.assertEqual(message.conversation, self.conversation_a)
        self.assertEqual(message.role, Message.Role.USER)

        assistant_message = Message.objects.get(
            conversation=self.conversation_a,
            role=Message.Role.ASSISTANT,
        )

        self.assertEqual(assistant_message.content, "Test AI response")

        mock_responder.generate_response.assert_called_once_with(
            [
                {
                    "role": "user",
                    "content": "Message belonging to Account A",
                },
                {
                    "role": "user",
                    "content": "A new message from Account A",
                },
            ]
        )

        messages = list(Message.objects.filter(conversation=self.conversation_a))

        self.assertEqual(
            [item.role for item in messages],
            [
                Message.Role.USER,
                Message.Role.USER,
                Message.Role.ASSISTANT,
            ],
        )

        list_response = self.client.get(self.list_url)

        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            [item["role"] for item in list_response.data],
            ["USER", "USER", "ASSISTANT"],
        )

    @patch("apps.chat.views.get_responder")
    def test_first_user_message_generates_conversation_title(
        self,
        mock_get_responder,
    ):
        mock_get_responder.return_value.generate_response.return_value = (
            "Test AI response"
        )

        conversation = Conversation.objects.create(
            account=self.account_a,
            title="New conversation",
        )

        url = reverse(
            "message-list-create",
            kwargs={"conversation_id": conversation.id},
        )

        content = "How does Django authentication work?"

        response = self.client.post(
            url,
            {
                "role": "USER",
                "content": content,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        conversation.refresh_from_db()

        self.assertEqual(conversation.title, content)

    @patch("apps.chat.views.get_responder")
    def test_subsequent_user_message_does_not_change_title(
        self,
        mock_get_responder,
    ):
        mock_get_responder.return_value.generate_response.return_value = (
            "Test AI response"
        )

        original_title = self.conversation_a.title

        response = self.client.post(
            self.list_url,
            {
                "role": "USER",
                "content": "This is another question.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        self.conversation_a.refresh_from_db()

        self.assertEqual(self.conversation_a.title, original_title)

    @patch("apps.chat.views.get_responder")
    def test_long_first_message_title_is_truncated_to_255_characters(
        self,
        mock_get_responder,
    ):
        mock_get_responder.return_value.generate_response.return_value = (
            "Test AI response"
        )

        conversation = Conversation.objects.create(
            account=self.account_a,
            title="New conversation",
        )

        url = reverse(
            "message-list-create",
            kwargs={"conversation_id": conversation.id},
        )

        content = "A" * 300

        response = self.client.post(
            url,
            {
                "role": "USER",
                "content": content,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        conversation.refresh_from_db()

        self.assertEqual(len(conversation.title), 255)
        self.assertEqual(conversation.title, content[:255])

    @patch("apps.chat.views.get_responder")
    def test_message_exchange_updates_conversation_activity(
        self,
        mock_get_responder,
    ):
        mock_get_responder.return_value.generate_response.return_value = (
            "Test AI response"
        )

        old_timestamp = timezone.now() - timedelta(days=1)

        Conversation.objects.filter(
            pk=self.conversation_a.pk,
        ).update(updated_at=old_timestamp)

        response = self.client.post(
            self.list_url,
            {
                "role": "USER",
                "content": "Update conversation activity.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        self.conversation_a.refresh_from_db()

        self.assertGreater(
            self.conversation_a.updated_at,
            old_timestamp,
        )

    def test_client_cannot_create_assistant_message(self):
        response = self.client.post(
            self.list_url,
            {
                "role": "ASSISTANT",
                "content": "Pretend assistant response",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(
            Message.objects.filter(
                conversation=self.conversation_a,
                content="Pretend assistant response",
            ).exists()
        )

    def test_client_cannot_create_system_message(self):
        response = self.client.post(
            self.list_url,
            {
                "role": "SYSTEM",
                "content": "Pretend system instruction",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(
            Message.objects.filter(
                conversation=self.conversation_a,
                content="Pretend system instruction",
            ).exists()
        )

    def test_cannot_create_message_in_another_accounts_conversation(self):
        url = reverse(
            "message-list-create",
            kwargs={"conversation_id": self.conversation_b.id},
        )

        response = self.client.post(
            url,
            {
                "role": "USER",
                "content": "Unauthorized message",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        self.assertFalse(
            Message.objects.filter(
                conversation=self.conversation_b,
                content="Unauthorized message",
            ).exists()
        )

    def test_cannot_retrieve_another_accounts_message(self):
        url = reverse(
            "message-detail",
            kwargs={"pk": self.message_b.id},
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_client_cannot_change_own_message_role_to_assistant(self):
        url = reverse(
            "message-detail",
            kwargs={"pk": self.message_a.id},
        )

        response = self.client.patch(
            url,
            {"role": "ASSISTANT"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.message_a.refresh_from_db()
        self.assertEqual(self.message_a.role, Message.Role.USER)

    def test_cannot_update_another_accounts_message(self):
        url = reverse(
            "message-detail",
            kwargs={"pk": self.message_b.id},
        )

        response = self.client.patch(
            url,
            {"content": "Unauthorized modification"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        self.message_b.refresh_from_db()

        self.assertEqual(
            self.message_b.content,
            "Message belonging to Account B",
        )

    def test_cannot_delete_another_accounts_message(self):
        url = reverse(
            "message-detail",
            kwargs={"pk": self.message_b.id},
        )

        response = self.client.delete(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        self.assertTrue(Message.objects.filter(id=self.message_b.id).exists())

    @patch("apps.chat.views.get_responder")
    def test_conversation_history_includes_previous_assistant_message(
        self,
        mock_get_responder,
    ):
        mock_responder = mock_get_responder.return_value
        mock_responder.generate_response.return_value = "Another AI response"

        Message.objects.create(
            conversation=self.conversation_a,
            role=Message.Role.ASSISTANT,
            content="Previous assistant response",
        )

        response = self.client.post(
            self.list_url,
            {
                "role": "USER",
                "content": "Follow-up question",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        mock_responder.generate_response.assert_called_once_with(
            [
                {
                    "role": "user",
                    "content": "Message belonging to Account A",
                },
                {
                    "role": "assistant",
                    "content": "Previous assistant response",
                },
                {
                    "role": "user",
                    "content": "Follow-up question",
                },
            ]
        )
