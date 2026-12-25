# MedChat

MedChat is an offline-first Flutter patient application and a React/Next.js web administration application, both backed by a Django REST API. The current implementation combines local Drift persistence, authenticated account conversations, per-message idempotency, persistent USER-to-ASSISTANT reply associations, a chat-specific synchronization service, deterministic NLU routing, and a replaceable AI responder boundary (currently Gemma 4 through LiteRT-LM).

## Repository layout

- `med_chat/` — Flutter patient application and Widgetbook.
- `med_chat_admin/` — React/Next.js web administration frontend (static export).
- `backends/django_chat/` — Django/DRF modular-monolith backend, including `web_admin_api/`, the centralized Admin API bridge.
- `docs/` — project guides, implementation records, and platform specifications.

## Current development baseline — 25 December 2026

- Flutter local database schema: **version 7**. The additive v7 migration persists nullable `reply_to` associations on messages.
- Django chat migrations: through **`0008_conversation_pending_action`** for the current feature set.
- New USER messages carry a client-generated UUID v4 (`client_message_id`) for per-conversation idempotency.
- Each generated ASSISTANT message stores a nullable `reply_to` foreign key to the USER message it answers. The API exposes this value as a read-only UUID field.
- The conversation model stores pending-action context for doctor-availability and pharmacy-hours continuation, including task switching, reset detection, timestamps, and expiration.
- Appointment interactions are integrated into the chat through compact booking/cancellation action markers, booking and cancellation event cards, and the existing appointment GENUI dialog. The standalone calendar/booking entry point and Ongoing appointment views remain available.
- Successful appointment booking now displays a compact confirmation dialog (doctor, date, and time); the user taps **OK** before returning to the caller, after which the chat can append the appointment event card.
- The Flutter client persists reply associations and uses them to group responses with their originating questions. Legacy messages may have no association and use the compatibility fallback.
- `ChatSyncService` persists and retries pending messages and deletion tombstones on chat initialization, connectivity restoration, app resume, and relevant operations. A general-purpose operation engine and continuously scheduled worker while the app is terminated are not implemented.
- Doctor availability supports specific dates, calendar weeks, and calendar months in Indonesian and English. Week/month queries inspect the requested period and show the nearest available day plus other available dates.
- The seeded healthcare schedule data currently covers **1 November–31 December 2026**. A request for January 2027 can correctly return no availability until schedules for that period are added.
- Voice input supports Indonesian and English with an independent persisted voice-language preference, a live microphone-level waveform on Flutter Web, and a six-line read-only transcript panel during recording.
- Voice and text drafts are isolated: entering voice mode clears the text composer; Discard clears the voice transcript; Submit sends the latest recognized transcript and returns to an empty text composer. Delayed speech-recognition callbacks are ignored after voice mode ends.
- Voice mode uses explicit Discard and Submit actions, a responsive listening control row, and an animated composer-size transition. Assistant responses are not automatically spoken; existing manual read-aloud remains available.
- The application is deliberately chat-first: the primary destinations are **Chat, Services, Status, and Notifications**. There is no home dashboard; service discovery and appointment actions remain contextual or available from Services.
- The app-launch splash is shown while authentication is restored. A separate, brief branded transition is shown only after a successful interactive login, then routes directly to Chat. Returning authenticated users go from the initial splash directly to Chat.
- The global header uses two rows: account avatar/name and Settings on the first row; the active section title on the second. On Chat, the title shares that row with **New Chat**, **History**, and **Copy** actions. The account menu contains Profile and Logout.
- Developer Settings are debug-build-only and provide a persisted backend API URL override, Localhost/Android Emulator/LAN presets, a connection test, and build information. The page uses spaced sections for mobile readability. Release builds cannot enable developer mode.
- Status uses Active and History tabs and shows an active-appointment count badge. Notifications has an inbox destination; an unread-count badge is not connected because no notification data source/API is implemented yet.

## Web Admin

The web administration frontend is a Next.js + TypeScript application in `med_chat_admin/`. It is separate from the Flutter patient application and communicates with Django through the frontend-independent `backends/django_chat/web_admin_api/` API.

See [Web Admin Architecture](docs/WEB_ADMIN_ARCHITECTURE.md) for the component boundaries, local development setup, API contract, and static deployment approach.

### Development

#### React Web Admin

```bash
cd med_chat_admin
npm install
# Create .env.local with NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000/api/admin/
npm run dev
```

Open `http://localhost:3000`. The Django backend must be running and `web_admin_api` must be enabled.

#### Flutter

```bash
cd med_chat
flutter pub get
dart run build_runner build --delete-conflicting-outputs
dart format lib test
flutter analyze
flutter test
```

#### Django

```bash
cd backends/django_chat
python manage.py migrate
python manage.py makemigrations --check --dry-run
python manage.py seed_pharmacies
python manage.py test apps.chat.tests.test_message_api.MessageAPITests
python manage.py test apps.chat.tests.test_pharmacy_context_switching
python manage.py test apps.healthcare.test_pharmacy_services
```

The developer-reported focused regression command for doctor availability, schedule presentation, next-available follow-ups, and NLU date extraction passed **46 tests** on 17 December 2026:

```bash
python manage.py test apps.chat.tests.test_doctor_schedule_presentation apps.chat.tests.test_doctor_availability_phrasing apps.chat.tests.test_coordinator_next_available apps.chat.tests.test_nlu_engine
```

This is a focused test run, not a claim that the complete Django suite passed in that session. The persistent reply association feature was previously verified with 50 passing Flutter tests, a clean `flutter analyze`, and 19 passing `MessageAPITests`; rerun checks against the checkout being used.

**Known limitation:** simultaneous first-time submissions with the same idempotency key encounter a SQLite `database table is locked` error in the current concurrency test environment. This scenario is deliberately deferred until PostgreSQL migration. The five-minute processing lease also has no heartbeat/renewal mechanism; see [Chat Message Idempotency](docs/CHAT_MESSAGE_IDEMPOTENCY.md).

## Documentation

Start with the [Documentation Index](docs/README.md), then see:

- [Project Overview](docs/PROJECT_OVERVIEW.md)
- [Development Roadmap](docs/DEVELOPMENT_ROADMAP.md)
- [Conversation Context Manager](docs/CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md)
- [Flutter Patient Client Guide](docs/med_chat/README.md)
- [Web Admin Architecture](docs/WEB_ADMIN_ARCHITECTURE.md)
- [Django Chat Backend Guide](docs/backends/django_chat/README.md)
- [Healthcare Domain](docs/backends/django_chat/HEALTHCARE.md)
- [Conversation Coordination and NLU](docs/backends/django_chat/CONVERSATION_COORDINATION.md)
- [Chat Message Idempotency](docs/CHAT_MESSAGE_IDEMPOTENCY.md)
- [Persistent Reply Association](docs/CHAT_MESSAGE_REPLY_ASSOCIATION.md)
- [Platform Specifications](docs/platform/README.md)

## Current conversation context and pharmacy MVP

The Django coordinator uses `ConversationContextManager` to continue supported tasks, merge explicitly supplied entities, switch between doctor availability and pharmacy-hours requests, detect explicit resets, and expire stale context after the configured TTL. This is an initial domain-light context-resolution component, not a general workflow engine.

Pharmacy directory data is stored in the existing `AppSetting` JSON configuration (`pharmacy_directory`), so the MVP requires no healthcare model migration. The `seed_pharmacies` command installs three fictional demo pharmacies with different weekly hours. Replace all demo names, addresses, phone numbers, and hours with verified data before production use. See [Pharmacy Data Setup](backends/django_chat/PHARMACY_DATA_SETUP.md), [Conversation Coordination](docs/backends/django_chat/CONVERSATION_COORDINATION.md), and [Context Manager](docs/CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md).

## Facility discovery — planned, not implemented

A general facility question such as `klinik yang tersedia di mana saja?` is expected to list all registered facilities without inheriting the active doctor specialty or date range. A question such as `klinik untuk jantung di mana saja?` is expected to list facilities that support the named specialty, without showing doctor schedules. These are separate facility-discovery behaviors and are not implemented by the current doctor-availability flow yet. They are recorded as a next NLU/domain feature in the [Development Roadmap](docs/DEVELOPMENT_ROADMAP.md).

## Current issues to carry forward — 20 December 2026

- **Flutter Web text rendering:** Chrome displays the conversation again, but some glyphs appear as empty squares and digits/spacing in schedule text look abnormal. The raw Django Markdown supplied during manual testing contains the expected characters, so investigate Flutter-side Markdown/text styling, font fallback, letter spacing, Unicode dash/list rendering, and custom appointment-card/timestamp text. Root cause is not yet confirmed.
- **Informal Indonesian cancellation phrasing:** `saya mau batalkan` is recognized and displays active appointment choices, but `saya mau batalin booking` currently falls through to an unrelated doctor-selection response. Extend cancellation recognition for informal Indonesian and mixed-language variants, ensure cancellation routing takes priority, and add regression tests.

These are known follow-up defects, not completed fixes. Preserve the working Android booking flow and Chrome startup/rendering while investigating them.
