from django.db import IntegrityError, transaction

from .models import Account, AuthIdentity

DJANGO_PROVIDER = "django"


def get_account_for_django_user(user):
    """
    Resolve a Django User to its MedChat Account.

    Create an Account and AuthIdentity if this is
    the user's first interaction with MedChat.
    """

    if not user.is_authenticated:
        raise ValueError("User must be authenticated.")

    provider_user_id = str(user.pk)

    try:
        with transaction.atomic():

            identity = (
                AuthIdentity.objects.select_related("account")
                .filter(
                    provider=DJANGO_PROVIDER,
                    provider_user_id=provider_user_id,
                )
                .first()
            )

            if identity:
                return identity.account

            account = Account.objects.create()

            AuthIdentity.objects.create(
                account=account,
                provider=DJANGO_PROVIDER,
                provider_user_id=provider_user_id,
            )

            return account

    except IntegrityError:
        # Another request may have created the identity
        # concurrently. Retrieve the existing mapping.
        identity = AuthIdentity.objects.select_related("account").get(
            provider=DJANGO_PROVIDER,
            provider_user_id=provider_user_id,
        )

        return identity.account
