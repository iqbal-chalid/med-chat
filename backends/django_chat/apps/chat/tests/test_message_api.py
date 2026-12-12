from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier, Event
from unittest.mock import patch

from django.db import close_old_connections
from django.test import TransactionTestCase
from django.urls import reverse
from django.utils import timezone

from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from apps.accounts.models import Account
from apps.chat.models import Conversation, Message
from apps.chat.responders import AIProviderError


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
        self.assertIsNone(message.reply_to)

        assistant_message = Message.objects.get(
            conversation=self.conversation_a,
            role=Message.Role.ASSISTANT,
        )

        self.assertEqual(assistant_message.content, "Test AI response")
        self.assertEqual(assistant_message.reply_to, message)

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
        assistant_data = next(
            item for item in list_response.data if item["role"] == "ASSISTANT"
        )
        self.assertEqual(
            str(assistant_data["reply_to"]),
            str(message.id),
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

    @patch("apps.chat.views.get_responder")
    def test_repeated_client_message_id_does_not_generate_duplicate_response(
        self, mock_get_responder
    ):
        mock_get_responder.return_value.generate_response.return_value = (
            "Stable response"
        )
        client_message_id = "a7f92b3e-7d81-4a12-9c65-123456789abc"
        payload = {
            "role": "USER",
            "content": "Retry-safe message",
            "client_message_id": client_message_id,
        }

        first = self.client.post(self.list_url, payload, format="json")
        second = self.client.post(self.list_url, payload, format="json")

        self.assertEqual(first.status_code, status.HTTP_201_CREATED)
        self.assertEqual(second.status_code, status.HTTP_200_OK)
        self.assertEqual(first.data["id"], second.data["id"])
        self.assertEqual(first.data["processing_status"], "COMPLETED")
        self.assertEqual(second.data["processing_status"], "COMPLETED")
        self.assertEqual(
            Message.objects.filter(
                conversation=self.conversation_a,
                client_message_id=client_message_id,
            ).count(),
            1,
        )
        self.assertEqual(
            Message.objects.filter(
                conversation=self.conversation_a, role=Message.Role.ASSISTANT
            ).count(),
            1,
        )
        mock_get_responder.assert_called_once()

    @patch("apps.chat.views.get_responder")
    def test_same_client_message_id_with_different_content_returns_conflict(
        self, mock_get_responder
    ):
        mock_get_responder.return_value.generate_response.return_value = (
            "Original response"
        )
        client_message_id = "a7f92b3e-7d81-4a12-9c65-123456789abc"
        first = self.client.post(
            self.list_url,
            {
                "role": "USER",
                "content": "Original",
                "client_message_id": client_message_id,
            },
            format="json",
        )
        second = self.client.post(
            self.list_url,
            {
                "role": "USER",
                "content": "Changed",
                "client_message_id": client_message_id,
            },
            format="json",
        )

        self.assertEqual(first.status_code, status.HTTP_201_CREATED)
        self.assertEqual(second.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(
            Message.objects.filter(
                conversation=self.conversation_a,
                client_message_id=client_message_id,
            ).count(),
            1,
        )

    def test_retry_of_processing_message_returns_accepted_without_reprocessing(self):
        from uuid import uuid4

        message_id = uuid4()
        message = Message.objects.create(
            conversation=self.conversation_a,
            role=Message.Role.USER,
            content="Still processing",
            client_message_id=message_id,
            processing_status=Message.ProcessingStatus.PROCESSING,
            processing_started_at=timezone.now(),
        )

        with patch("apps.chat.views.get_responder") as mock_get_responder:
            response = self.client.post(
                self.list_url,
                {
                    "role": "USER",
                    "content": message.content,
                    "client_message_id": str(message_id),
                },
                format="json",
            )

        self.assertEqual(response.status_code, status.HTTP_202_ACCEPTED)
        self.assertEqual(response.data["processing_status"], "PROCESSING")
        self.assertEqual(str(response.data["id"]), str(message.id))
        mock_get_responder.assert_not_called()

    @patch("apps.chat.views.ConversationCoordinator.process")
    def test_failed_message_can_be_retried_without_duplicate(
        self,
        mock_process,
    ):
        client_message_id = "b7f92b3e-7d81-4a12-9c65-123456789abc"

        payload = {
            "role": "USER",
            "content": "Test failure and retry",
            "client_message_id": client_message_id,
        }

        # First attempt fails; second attempt succeeds.
        mock_process.side_effect = [
            AIProviderError("Temporary provider failure"),
            "Recovered response",
        ]

        first = self.client.post(
            self.list_url,
            payload,
            format="json",
        )

        self.assertEqual(
            first.status_code,
            status.HTTP_503_SERVICE_UNAVAILABLE,
        )

        user_message = Message.objects.get(
            conversation=self.conversation_a,
            client_message_id=client_message_id,
        )

        self.assertEqual(
            user_message.processing_status,
            Message.ProcessingStatus.FAILED,
        )
        self.assertIsNone(user_message.processing_started_at)

        self.assertEqual(
            Message.objects.filter(
                conversation=self.conversation_a,
                role=Message.Role.ASSISTANT,
            ).count(),
            0,
        )

        original_message_id = user_message.id

        # Retry using the same UUID and content.
        second = self.client.post(
            self.list_url,
            payload,
            format="json",
        )

        # Retrying an existing message returns 200, not 201.
        self.assertEqual(
            second.status_code,
            status.HTTP_200_OK,
        )

        user_message.refresh_from_db()

        self.assertEqual(user_message.id, original_message_id)
        self.assertEqual(
            user_message.processing_status,
            Message.ProcessingStatus.COMPLETED,
        )
        self.assertIsNone(user_message.processing_started_at)

        self.assertEqual(
            Message.objects.filter(
                conversation=self.conversation_a,
                client_message_id=client_message_id,
            ).count(),
            1,
        )

        self.assertEqual(
            Message.objects.filter(
                conversation=self.conversation_a,
                role=Message.Role.ASSISTANT,
            ).count(),
            1,
        )

        self.assertEqual(mock_process.call_count, 2)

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


class MessageAPIConcurrencyTests(TransactionTestCase):
    """Concurrency tests that require committed transactions and separate DB connections."""

    def setUp(self):
        self.account = Account.objects.create()
        self.conversation = Conversation.objects.create(
            account=self.account,
            title="Concurrency test conversation",
        )
        self.url = reverse(
            "message-list-create",
            kwargs={"conversation_id": self.conversation.id},
        )

    @patch("apps.chat.views.ConversationCoordinator.process")
    def test_duplicate_request_during_processing_does_not_generate_twice(
        self,
        mock_process,
    ):
        client_message_id = "c7f92b3e-7d81-4a12-9c65-123456789abc"
        payload = {
            "role": "USER",
            "content": "Concurrent retry-safe message",
            "client_message_id": client_message_id,
        }

        processing_started = Event()
        allow_processing_to_finish = Event()

        def hold_processing(messages):
            processing_started.set()
            if not allow_processing_to_finish.wait(timeout=10):
                raise TimeoutError("Test did not release the AI processing wait.")
            return "Concurrent response"

        mock_process.side_effect = hold_processing

        account_id = self.account.pk
        url = self.url

        def submit_first_request():
            close_old_connections()
            try:
                account = Account.objects.get(pk=account_id)
                client = APIClient()
                client.force_authenticate(user=account)
                response = client.post(url, payload, format="json")
                return response.status_code, response.data
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=1) as executor:
            first_request = executor.submit(submit_first_request)

            try:
                self.assertTrue(
                    processing_started.wait(timeout=5),
                    "The first request did not reach AI processing in time.",
                )

                second_client = APIClient()
                second_client.force_authenticate(user=self.account)
                second_response = second_client.post(
                    self.url,
                    payload,
                    format="json",
                )
            finally:
                allow_processing_to_finish.set()

            first_status, first_data = first_request.result(timeout=10)

        self.assertEqual(first_status, status.HTTP_201_CREATED)
        self.assertEqual(second_response.status_code, status.HTTP_202_ACCEPTED)
        self.assertEqual(second_response.data["processing_status"], "PROCESSING")
        self.assertEqual(
            str(second_response.data["id"]),
            str(first_data["id"]),
        )

        user_messages = Message.objects.filter(
            conversation=self.conversation,
            role=Message.Role.USER,
            client_message_id=client_message_id,
        )
        self.assertEqual(user_messages.count(), 1)

        user_message = user_messages.get()
        self.assertEqual(
            user_message.processing_status,
            Message.ProcessingStatus.COMPLETED,
        )

        self.assertEqual(
            Message.objects.filter(
                conversation=self.conversation,
                role=Message.Role.ASSISTANT,
            ).count(),
            1,
        )
        mock_process.assert_called_once()

    @patch("apps.chat.views.ConversationCoordinator.process")
    def test_simultaneous_first_submissions_with_same_idempotency_key(
        self,
        mock_process,
    ):
        client_message_id = "a8f92b3e-7d81-4a12-9c65-123456789abc"
        payload = {
            "role": "USER",
            "content": "Simultaneous first submission",
            "client_message_id": client_message_id,
        }

        barrier = Barrier(2)
        mock_process.return_value = "Single response"

        account_id = self.account.pk
        url = self.url

        def submit_request():
            close_old_connections()
            try:
                account = Account.objects.get(pk=account_id)
                client = APIClient()
                client.force_authenticate(user=account)

                # Release both requests together, before either POST begins.
                barrier.wait(timeout=10)

                response = client.post(
                    url,
                    payload,
                    format="json",
                )
                return response.status_code, response.data
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [
                executor.submit(submit_request),
                executor.submit(submit_request),
            ]
            results = [future.result(timeout=20) for future in futures]

        statuses = [status_code for status_code, _ in results]

        # One request creates the message. The other either sees it processing
        # (202) or sees it completed (200), depending on scheduling.
        self.assertEqual(statuses.count(status.HTTP_201_CREATED), 1)
        self.assertEqual(len(statuses), 2)
        self.assertIn(
            next(code for code in statuses if code != status.HTTP_201_CREATED),
            (status.HTTP_200_OK, status.HTTP_202_ACCEPTED),
        )

        user_messages = Message.objects.filter(
            conversation=self.conversation,
            role=Message.Role.USER,
            client_message_id=client_message_id,
        )
        self.assertEqual(user_messages.count(), 1)

        self.assertEqual(
            Message.objects.filter(
                conversation=self.conversation,
                role=Message.Role.ASSISTANT,
            ).count(),
            1,
        )
        mock_process.assert_called_once()
