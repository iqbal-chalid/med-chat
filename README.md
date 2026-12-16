# MedChat

MedChat is an offline-first Flutter chat client backed by a Django REST API. The current implementation combines local Drift persistence, account-scoped conversations, per-message idempotent submission, persistent user-to-assistant reply associations, deterministic NLU routing, and an AI responder abstraction (currently Gemma 4 through LiteRT-LM).

## Repository layout

- `med_chat/` — Flutter application and Widgetbook.
- `backends/django_chat/` — Django/DRF modular-monolith backend.
- `docs/` — project guides, implementation records, and platform specifications.

## Current development baseline

- Flutter local database schema: **version 7**. The additive v7 migration persists nullable `reply_to` associations on messages.
- Django chat migrations: through **`0008_conversation_pending_action`** for the current feature set.
- New USER messages carry a client-generated UUID v4 (`client_message_id`) for per-conversation idempotency.
- Each generated ASSISTANT message stores a nullable `reply_to` foreign key to the USER message it answers. The API exposes this value as a read-only UUID field.
- The conversation model includes persisted pending-action context used by the current doctor-availability clarification/continuation flow.
- The Flutter client persists the association locally and uses it to group responses with their originating questions. Legacy messages may have no association and use the list's compatibility fallback.
- A chat-specific `ChatSyncService` persists and retries pending messages and deletion tombstones on chat initialization, connectivity restoration, app resume, and relevant operations. Offline composition and synchronization have been exercised manually; a general-purpose operation engine and continuously scheduled background worker while the app is terminated are not implemented.

## Development

### Flutter

```bash
cd med_chat
flutter pub get
dart run build_runner build --delete-conflicting-outputs
dart format lib test
flutter analyze
flutter test
```

### Django

```bash
cd backends/django_chat
python manage.py migrate
python manage.py makemigrations --check --dry-run
python manage.py test apps.chat.tests.test_message_api.MessageAPITests
```

The recorded verification for the persistent reply association feature is 50 passing Flutter tests, a clean `flutter analyze`, and 19 passing `MessageAPITests`. These are the results reported from the development environment; rerun the commands on the checkout being used.

**Known limitation:** simultaneous first-time submissions with the same idempotency key encounter a SQLite `database table is locked` error in the current concurrency test environment. This scenario is deliberately deferred until PostgreSQL migration. Do not treat it as a passing concurrency test.

## Documentation

Start with the [Documentation Index](docs/README.md), then see:

- [Project Overview](docs/PROJECT_OVERVIEW.md)
- [Development Roadmap](docs/DEVELOPMENT_ROADMAP.md)
- [Conversation Context Manager — Next Phase](docs/CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md)
- [Flutter Client Guide](docs/med_chat/README.md)
- [Django Chat Backend Guide](docs/backends/django_chat/README.md)
- [Chat Message Idempotency](docs/CHAT_MESSAGE_IDEMPOTENCY.md)
- [Persistent Reply Association](docs/CHAT_MESSAGE_REPLY_ASSOCIATION.md)

## Next planned phase: Conversation Context Manager

The next planned phase is to add a reusable backend context manager for task continuation, entity updates, topic switching, explicit reset, and context expiration. This is planned work, not implemented functionality. See [Conversation Context Manager Next Phase](docs/CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md) for the design, boundaries, examples, and acceptance tests.
