from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework.exceptions import AuthenticationFailed
from .models import Account

from .serializers import LoginSerializer
from .services import get_account_for_django_user
from .tokens import AccountRefreshToken


class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = LoginSerializer(
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data["user"]

        account = get_account_for_django_user(user)

        refresh = AccountRefreshToken.for_account(account)

        return Response(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "account": {
                    "id": str(account.id),
                },
            },
            status=status.HTTP_200_OK,
        )


class AccountTokenRefreshView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        raw_refresh = request.data.get("refresh")

        if not raw_refresh:
            return Response(
                {"detail": "Refresh token required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            refresh = AccountRefreshToken(raw_refresh)
        except TokenError:
            raise AuthenticationFailed("Invalid or expired refresh token.")

        account_id = refresh.get("account_id")

        if not account_id or not Account.objects.filter(pk=account_id).exists():
            raise AuthenticationFailed("Account not found.")

        return Response(
            {
                "access": str(refresh.access_token),
            },
            status=status.HTTP_200_OK,
        )
