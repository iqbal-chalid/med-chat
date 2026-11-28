from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import Account
from apps.chat.models import Conversation


class ConversationAPITests(APITestCase):

    def setUp(self):
        # Create two independent accounts.
        self.account_a = Account.objects.create()
        self.account_b = Account.objects.create()

        self.conversation_a = Conversation.objects.create(
            account=self.account_a,
            title="Account A conversation",
        )

        self.conversation_b = Conversation.objects.create(
            account=self.account_b,
            title="Account B conversation",
        )

        self.list_url = reverse("conversation-list-create")

        # Authenticate as Account A.
        self.client.force_authenticate(user=self.account_a)

    def create_conversation(self, title="New conversation"):
        return self.client.post(
            self.list_url,
            {"title": title},
            format="json",
        )

    def test_list_own_conversations(self):
        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(
            str(response.data[0]["id"]),
            str(self.conversation_a.id),
        )
        self.assertIn("session_number", response.data[0])

    def test_create_conversation(self):
        response = self.create_conversation()

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        conversation = Conversation.objects.get(id=response.data["id"])

        self.assertEqual(conversation.account, self.account_a)
        self.assertEqual(conversation.title, "New conversation")
        self.assertEqual(conversation.session_number, 1)
        self.assertEqual(response.data["session_number"], 1)

    def test_client_cannot_override_session_number(self):
        response = self.client.post(
            self.list_url,
            {
                "title": "Attempted session number override",
                "session_number": 999,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        conversation = Conversation.objects.get(id=response.data["id"])

        self.assertEqual(conversation.session_number, 1)
        self.assertEqual(response.data["session_number"], 1)

        detail_url = reverse(
            "conversation-detail",
            kwargs={"pk": conversation.id},
        )

        update_response = self.client.patch(
            detail_url,
            {"session_number": 999},
            format="json",
        )

        self.assertEqual(update_response.status_code, status.HTTP_200_OK)

        conversation.refresh_from_db()

        self.assertEqual(conversation.session_number, 1)
        self.assertEqual(update_response.data["session_number"], 1)

    def test_session_numbers_are_sequential(self):
        first_response = self.create_conversation("Session 1")
        second_response = self.create_conversation("Session 2")
        third_response = self.create_conversation("Session 3")

        self.assertEqual(first_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(second_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(third_response.status_code, status.HTTP_201_CREATED)

        conversations = [
            Conversation.objects.get(id=response.data["id"])
            for response in [
                first_response,
                second_response,
                third_response,
            ]
        ]

        self.assertEqual(
            [conversation.session_number for conversation in conversations],
            [1, 2, 3],
        )

    def test_session_numbers_are_independent_per_account(self):
        first_response = self.create_conversation("Account A Session")

        self.client.force_authenticate(user=self.account_b)

        second_response = self.create_conversation("Account B Session")

        self.assertEqual(first_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(second_response.status_code, status.HTTP_201_CREATED)

        conversation_a = Conversation.objects.get(id=first_response.data["id"])
        conversation_b = Conversation.objects.get(id=second_response.data["id"])

        self.assertEqual(conversation_a.session_number, 1)
        self.assertEqual(conversation_b.session_number, 1)

    def test_deleted_session_number_is_not_reused(self):
        first_response = self.create_conversation("First session")

        self.assertEqual(first_response.status_code, status.HTTP_201_CREATED)

        first_conversation = Conversation.objects.get(id=first_response.data["id"])

        delete_url = reverse(
            "conversation-detail",
            kwargs={"pk": first_conversation.id},
        )

        delete_response = self.client.delete(delete_url)

        self.assertEqual(delete_response.status_code, status.HTTP_204_NO_CONTENT)

        second_response = self.create_conversation("Second session")

        self.assertEqual(second_response.status_code, status.HTTP_201_CREATED)

        second_conversation = Conversation.objects.get(id=second_response.data["id"])

        self.assertEqual(second_conversation.session_number, 2)

    def test_client_cannot_assign_another_account(self):
        response = self.client.post(
            self.list_url,
            {
                "title": "Attempted ownership override",
                "account": str(self.account_b.id),
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        conversation = Conversation.objects.get(id=response.data["id"])

        self.assertEqual(conversation.account, self.account_a)
        self.assertNotEqual(conversation.account, self.account_b)

    def test_cannot_retrieve_another_accounts_conversation(self):
        url = reverse(
            "conversation-detail",
            kwargs={"pk": self.conversation_b.id},
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_cannot_update_another_accounts_conversation(self):
        url = reverse(
            "conversation-detail",
            kwargs={"pk": self.conversation_b.id},
        )

        response = self.client.patch(
            url,
            {"title": "Unauthorized modification"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        self.conversation_b.refresh_from_db()

        self.assertEqual(
            self.conversation_b.title,
            "Account B conversation",
        )

    def test_cannot_delete_another_accounts_conversation(self):
        url = reverse(
            "conversation-detail",
            kwargs={"pk": self.conversation_b.id},
        )

        response = self.client.delete(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        self.assertTrue(Conversation.objects.filter(id=self.conversation_b.id).exists())
