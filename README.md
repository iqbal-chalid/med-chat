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
python manage.py seed_pharmacies
python manage.py test apps.chat.tests.test_message_api.MessageAPITests
python manage.py test apps.chat.tests.test_pharmacy_context_switching
python manage.py test apps.healthcare.test_pharmacy_services
```

The recorded verification for the persistent reply association feature is 50 passing Flutter tests, a clean `flutter analyze`, and 19 passing `MessageAPITests`. These are the results reported from the development environment; rerun the commands on the checkout being used.

**Known limitation:** simultaneous first-time submissions with the same idempotency key encounter a SQLite `database table is locked` error in the current concurrency test environment. This scenario is deliberately deferred until PostgreSQL migration. Do not treat it as a passing concurrency test.

## Documentation

Start with the [Documentation Index](docs/README.md), then see:

- [Project Overview](docs/PROJECT_OVERVIEW.md)
- [Development Roadmap](docs/DEVELOPMENT_ROADMAP.md)
- [Conversation Context Manager — implementation and remaining work](docs/CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md)
- [Pharmacy Data Setup](backends/django_chat/PHARMACY_DATA_SETUP.md)
- [Flutter Client Guide](docs/med_chat/README.md)
- [Django Chat Backend Guide](docs/backends/django_chat/README.md)
- [Chat Message Idempotency](docs/CHAT_MESSAGE_IDEMPOTENCY.md)
- [Persistent Reply Association](docs/CHAT_MESSAGE_REPLY_ASSOCIATION.md)

## Current conversation context and pharmacy MVP

The Django coordinator now supports doctor-availability and pharmacy-hours tasks with cross-turn context retention and task switching. Follow-ups can update a date while retaining a doctor specialty, retain pharmacy context when changing the requested weekday, and switch between pharmacy and doctor tasks. The first context-manager implementation also includes reset detection, task timestamps/expiration, and doctor-entity provenance. This is an initial backend slice; broader task coverage and lifecycle behavior remain future work.

Pharmacy directory data is stored in the existing `AppSetting` JSON configuration (`pharmacy_directory`), so this MVP requires no healthcare model migration. The `seed_pharmacies` command installs three fictional demo pharmacies with different weekly hours. Replace all demo names, addresses, phone numbers, and hours with verified data before production use. See [Pharmacy Data Setup](backends/django_chat/PHARMACY_DATA_SETUP.md), [Conversation Coordination](docs/backends/django_chat/CONVERSATION_COORDINATION.md), and [Context Manager Next Phase](docs/CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md).

Focused verification reported by the developer: 9 pharmacy/context-switching tests and 2 pharmacy-service tests passed. These are point-in-time results; rerun them on the current checkout when needed.
