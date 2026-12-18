from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework import status

from .services import get_account_for_django_user


class AccountProfileApiTests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.django_user = User.objects.create_user(
            username="iqbal",
            email="iqbal@example.com",
            password="test-password-123",
            first_name="Iqbal",
            last_name="Chalid",
        )
        self.account = get_account_for_django_user(self.django_user)
        self.client.force_authenticate(user=self.account)

    def test_profile_returns_name_email_and_username(self):
        response = self.client.get("/api/auth/profile/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["full_name"], "Iqbal Chalid")
        self.assertEqual(response.data["email"], "iqbal@example.com")
        self.assertEqual(response.data["username"], "iqbal")

    def test_profile_name_can_be_updated(self):
        response = self.client.patch(
            "/api/auth/profile/",
            {"full_name": "Iqbal C."},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["full_name"], "Iqbal C.")
        self.account.refresh_from_db()
        self.assertEqual(self.account.full_name, "Iqbal C.")

    def test_profile_rejects_empty_name(self):
        response = self.client.patch(
            "/api/auth/profile/",
            {"full_name": "   "},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_includes_profile_fields(self):
        self.client.force_authenticate(user=None)
        response = self.client.post(
            "/api/auth/login/",
            {"email": "iqbal@example.com", "password": "test-password-123"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["account"]["full_name"], "Iqbal Chalid")
        self.assertEqual(response.data["account"]["email"], "iqbal@example.com")
        self.assertEqual(response.data["account"]["username"], "iqbal")
