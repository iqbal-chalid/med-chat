from django.db import IntegrityError, transaction

from .models import Account, AuthIdentity

DJANGO_PROVIDER = "django"


def _initial_account_name(user):
    full_name = user.get_full_name().strip()
    return full_name or user.get_username() or user.email


def get_account_for_django_user(user):
    """Resolve a Django User to its MedChat Account."""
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
                account = identity.account
                if not account.full_name.strip():
                    account.full_name = _initial_account_name(user)
                    account.save(update_fields=["full_name", "updated_at"])
                return account

            account = Account.objects.create(
                full_name=_initial_account_name(user),
            )
            AuthIdentity.objects.create(
                account=account,
                provider=DJANGO_PROVIDER,
                provider_user_id=provider_user_id,
            )
            return account

    except IntegrityError:
        identity = AuthIdentity.objects.select_related("account").get(
            provider=DJANGO_PROVIDER,
            provider_user_id=provider_user_id,
        )
        return identity.account
