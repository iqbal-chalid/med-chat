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

    def test_list_own_conversations(self):
        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(
            str(response.data[0]["id"]),
            str(self.conversation_a.id),
        )

    def test_create_conversation(self):
        response = self.client.post(
            self.list_url,
            {"title": "New conversation"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        conversation = Conversation.objects.get(id=response.data["id"])

        self.assertEqual(conversation.account, self.account_a)
        self.assertEqual(conversation.title, "New conversation")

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

        # Ownership must come from the authenticated account.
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
