from rest_framework_simplejwt.tokens import RefreshToken


class AccountRefreshToken(RefreshToken):

    @classmethod
    def for_account(cls, account):
        token = cls()
        token["account_id"] = str(account.id)

        return token
