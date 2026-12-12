MedChat Django persistent reply_to patch

Based on med-chat(20261212-054537).zip.

Files are patch-only and should be copied into the matching paths in the project.

Changes:
- Adds nullable self-referential Message.reply_to FK (SET_NULL) for assistant-to-user association.
- Exposes reply_to in MessageSerializer as read-only API output.
- When generating an assistant response, stores reply_to=user_message.
- Extends message API test to verify persisted relation and serialized UUID.
- Adds migration 0007_message_reply_to.py.

Apply from backends/django_chat:
    python manage.py migrate
    python manage.py makemigrations --check --dry-run
    python manage.py test apps.chat.tests.test_message_api

The API response for an ASSISTANT message now includes reply_to containing the UUID of the USER message it answers. User-submitted messages have reply_to=null. The field is read-only; clients cannot choose or forge the association.

No database migration or tests have been run against your local environment by this patch generator.
