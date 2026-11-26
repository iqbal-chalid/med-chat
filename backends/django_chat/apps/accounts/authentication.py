from rest_framework.authentication import (
    BaseAuthentication,
    get_authorization_header,
)
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.tokens import AccessToken
from rest_framework_simplejwt.exceptions import TokenError

from .models import Account


class AccountJWTAuthentication(BaseAuthentication):

    def authenticate(self, request):
        header = get_authorization_header(request).split()

        if not header:
            return None

        if len(header) != 2:
            raise AuthenticationFailed("Invalid authorization header.")

        if header[0].lower() != b"bearer":
            return None

        raw_token = header[1]

        try:
            token = AccessToken(raw_token)
        except TokenError:
            raise AuthenticationFailed("Invalid or expired token.")

        account_id = token.get("account_id")

        if not account_id:
            raise AuthenticationFailed("Account identity missing.")

        try:
            account = Account.objects.get(pk=account_id)
        except (Account.DoesNotExist, ValueError):
            raise AuthenticationFailed("Account not found.")

        return (account, token)

    def authenticate_header(self, request):
        return "Bearer"
