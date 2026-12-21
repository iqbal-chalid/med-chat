# MedChat Flutter Client

## Purpose

The Flutter app is intended to evolve into the generic client runtime for a universal, server-driven conversational application platform. It should render supported GENUI components, apply server-provided theme/branding configuration, collect user interactions, and provide native/device capabilities.

Business rules and business-specific workflow definitions belong on the backend. A new business case should normally use existing Flutter capabilities rather than require a new business-specific Flutter page. Flutter changes remain necessary when the generic widget catalog or native capability set must expand.

## Requirements

Use Flutter and Dart versions compatible with `pubspec.yaml`.

## Getting started

```powershell
flutter pub get
flutter run -d chrome
```

List devices:

```powershell
flutter devices
flutter emulators
```

## Development checks

```powershell
flutter analyze
flutter test
```

Regenerate Drift code after database schema changes:

```powershell
dart run build_runner build --delete-conflicting-outputs
```

## Development API URLs

| Runtime              | API base URL            |
| -------------------- | ----------------------- |
| Chrome / Flutter Web | `http://127.0.0.1:8000` |
| Windows desktop      | `http://127.0.0.1:8000` |
| Android Emulator     | `http://10.0.2.2:8000`  |

These are local development settings. Production must use HTTPS and environment-appropriate server configuration.

## Current implementation

### Authentication

- Authenticated Account login through Django JWT.
- The Demo Account path has been removed from the current active application flow.
- Account login through Django JWT API.
- Session metadata in SharedPreferences.
- JWT tokens in `flutter_secure_storage`.
- Dio `ApiClient` with access-token attachment.

### Main navigation

The authenticated application uses a persistent Material 3 bottom navigation bar with four destinations:

| Destination | Route      | Responsibility                                                                                                                      | Current status                                                                                     |
| ----------- | ---------- | ----------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------- |
| **Chat**    | `/chat`    | Conversational interface and access to conversation history. History is part of Chat, not a separate bottom-navigation destination. | Existing chat functionality is retained. The Chat toolbar does not provide logout.                 |
| **Status** | `/status` | View active and historical service activity. | Appointment records are read from local Drift storage, refreshed from Django, and separated into **Active** and **History**. |
| **Actions** | `/actions` | Discover capabilities that users can initiate directly.                                                                             | UI placeholder; the Action Registry and action execution are not implemented.                      |
| **Profile** | `/profile` | View account information and access logout.                                                                                         | Displays the current account information and provides logout. Settings are not implemented.        |

The navigation is implemented by `app/router.dart` and `app/navigation/main_shell.dart`. GoRouter's `StatefulShellRoute.indexedStack` keeps each destination in its own navigation branch and preserves branch state while users switch destinations. Selecting the already-active destination returns that branch to its initial route.

The **Ongoing** label is user-facing terminology. The first integrated activity type is a doctor appointment; general workflow-instance aggregation remains future work. It is not a system-health or service-monitoring page.

The Chat page remains the primary conversational experience. This navigation change does not replace or redesign its message list, message input, conversation handling, or AI response flow. Logout is accessed from Profile rather than the Chat toolbar.

### Chat

- `ChatRepository` abstraction, with `ChatCoordinator` as the active authenticated-chat implementation.
- `ChatCoordinator` composes `DriftChatRepository` (local persistence) and `RemoteChatRepository` (Django API).
- Drift is the local source of truth for chat reads and the first write target for user messages; remote communication happens through the coordinator.
- String conversation IDs at the domain boundary.
- USER and ASSISTANT messages render as chat bubbles; SYSTEM messages are filtered from normal chat display.
- The Chat page supports multiple conversation sessions through a conversation-history sheet.
- Conversation titles are generated from the first user message and remain stable afterward. Each Account conversation receives a sequential session number; deleted numbers are not reused.
- Conversation history supports selecting and deleting individual sessions and starting a new session.
- Optimistic display of user messages while sending.
- Sending state is tracked per conversation, so a request in one session does not block sending in another session.
- Selection-operation guards prevent stale asynchronous loads from replacing a newer conversation selection.
- Current Dio settings: connect timeout 15 seconds, send timeout 30 seconds, receive timeout 120 seconds.

### Local-first chat and idempotent message submission (12 December 2026)

`ChatPage` reads the shared `AppDatabase` and shared `ApiClient` from the widget tree. It constructs:

- `DriftChatRepository(database)` for local conversations and messages.
- `RemoteChatDataSource(apiClient.dio)` and `RemoteChatRepository` for Django communication.
- `ChatCoordinator(localRepository, remoteRepository, userId)` as the repository passed to `ChatCubit`.

For each new USER message, `ChatCubit` generates an RFC 4122 UUID v4 and uses it as the local message identity and `client_message_id`. The message and UUID are persisted in Drift before the network request. The coordinator then resolves the remote conversation ID or creates a remote conversation, posts the message and UUID to Django, fetches the remote transcript, matches the USER message by `client_message_id`, marks the local message as synchronized, and inserts the ASSISTANT response into Drift. The assistant `reply_to` UUID is resolved to the corresponding local USER message and persisted in the `replyTo` column.

The backend endpoint remains responsible for NLU-first and AI-fallback processing. Flutter does not call Gemma or LiteRT-LM directly. Since the Django POST response represents the submitted USER message rather than the generated ASSISTANT message, the client fetches the transcript after the POST to retrieve the assistant response. If the server reports that the original request is still processing (HTTP 202), `RemoteChatRepository` polls the transcript. A manual retry resubmits the original `ChatMessage` with its original UUID; it does not generate a new key.

The user confirmed successful login and a basic message-response exchange. Message idempotency has separate backend and Flutter regression coverage; this does not imply that every AI/Gemma prompt is semantically validated.

### UI exploration

- Material 3 theme and centralized colors/theme files.
- A2UI processor/catalog exploration.
- Native DoctorCard component.
- UI Playground.
- Separate Widgetbook application.

## Persistent USER-to-ASSISTANT pairing (12 December 2026)

`ChatMessage.replyTo` is a nullable local message ID. The Drift `Messages` table stores it in schema v7, with an additive migration from v6. The remote repository reads the API `reply_to` UUID and resolves it to the stable local USER message identity before persisting the assistant message. An explicit server relationship takes precedence; the repository retains a chronological compatibility fallback for older API responses that do not include `reply_to`. `MessageList` groups assistant responses with their linked USER message. The association was verified to survive offline synchronization and a full app restart. See [Persistent Reply Association](../CHAT_MESSAGE_REPLY_ASSOCIATION.md).

## Current AI exchange and error behavior

In the authenticated chat flow, Flutter persists a USER message locally and then submits it to Django through `ChatCoordinator`. Django persists the user message, then routes it through `ConversationCoordinator`: recognized deterministic requests can be answered by NLU/domain logic, while unhandled requests invoke the configured AI responder. Django persists the resulting ASSISTANT response when processing succeeds. Flutter reloads the conversation messages and conversation summaries after the request.

If AI generation fails after the backend has saved the USER message, that user message remains in conversation history. Flutter reconciles the displayed messages and presents a transient, conversation-specific error panel beneath the corresponding user message. The panel shows a friendly message by default and can be expanded to reveal technical details. This presentation error is held in client state and is not persisted as a chat message. Starting another send in that conversation clears its previous transient message error.

Sending state and message errors are associated with conversation IDs. Switching to another session therefore does not move an error to the wrong conversation, and a request completing in the background must not overwrite the currently selected session's message list.

The chat supports the basic text exchange plus a feature-scoped appointment GENUI integration. Booking intent can render one compact Booking action that opens the existing booking dialog; cancellation intent can render active appointment choices; and booking/cancellation outcomes appear as append-only appointment event cards. This does not constitute general live server-driven GENUI rendering, a canonical AI Response Contract, or general action/workflow orchestration.

After a booking is confirmed by Django and persisted locally, the booking flow shows a compact success dialog with the doctor's name, date, and time. The user must tap **OK** to close it; then the booking route returns the appointment so the Chat caller can append its event card. The dialog does not repeat the full appointment details, which remain available in the chat card and Status/Ongoing views.

## Long-term client responsibilities

- Render generic chat and supported GENUI components.
- Apply bounded server-provided branding/theme tokens.
- Submit structured component events and user inputs.
- Handle loading, empty, error, unsupported-component, and offline states.
- Maintain compatibility with versioned server UI definitions.
- Keep business rules and domain-specific workflow decisions out of Flutter.

## Current limitations and follow-ups

- A limited application-configuration API is implemented for global settings and localized content. Server-driven theme/branding, versioning, caching, and administration are not yet implemented.
- No general dynamic server-driven GENUI workflow rendering beyond the feature-scoped appointment interactions.
- No workflow/action protocol implementation yet.
- Token refresh and expired-session recovery require further work.
- Per-message idempotency, persistent reply association, and durable local pending-work synchronization are implemented. `ChatSyncService` processes pending messages and deletion tombstones sequentially; it is triggered during chat initialization, connectivity restoration, app resume, and relevant chat operations. Drift schema v7 adds nullable `replyTo` persistence; the message list uses this relationship for response pairing and retains a compatibility fallback for legacy unlinked messages. A continuously running background worker, scheduled retries while the app is terminated, a general-purpose operation queue, and complete incremental history reconciliation remain incomplete.
- Simultaneous first-time message creation with the same idempotency key currently encounters `database table is locked` in the SQLite test environment. This concurrency scenario is deferred until PostgreSQL migration and validation; see [Chat Message Idempotency](../CHAT_MESSAGE_IDEMPOTENCY.md).
- Android device/emulator verification should complement Chrome testing.
- Registration/password reset and production-complete healthcare workflows remain incomplete. The first appointment booking/cancellation workflow is implemented, with production scheduling and concurrency hardening still required; see the [Healthcare Domain Guide](../backends/django_chat/HEALTHCARE.md).

## Related documentation

- [Project Overview](../PROJECT_OVERVIEW.md)
- [Architecture](../ARCHITECTURE.md)
- [UI Guidelines](../UI_GUIDELINES.md)
- [Widgetbook](../WIDGETBOOK.md)
- [Documentation Index](../README.md)
- [Development Roadmap](../DEVELOPMENT_ROADMAP.md)
- [Platform Specifications](../platform/README.md)
- [Backend Services](../backends/README.md)
- [Django Backend](../backends/django_chat/README.md)
- [Conversation Coordination and NLU](../backends/django_chat/CONVERSATION_COORDINATION.md)


## Application configuration and localized welcome (9 December 2026)

The Flutter client uses `PreferencesService` (`lib/core/storage/preferences_service.dart`) to retain the selected language code (`id` or `en`) locally. After entering the chat page, `RemoteConfigurationDataSource` (`lib/core/config/remote_configuration_data_source.dart`) requests `GET /api/configuration/?language={languageCode}` through the shared `ApiClient`. It reads the `welcome_message` item from the response's `content` list.

`ChatPage` passes the retrieved text to `ChatCubit`. For a new/empty chat, the cubit adds a temporary `ChatMessage` with assistant sender so the normal message list can render it. This item is presentation-only: it is not stored in Drift, posted to the Django message endpoint, or sent to Gemma. Existing conversations with messages are not given another welcome message. Starting a new chat displays the localized welcome again.

The configuration request is bounded by a short timeout and errors are handled as non-fatal. If the endpoint cannot be reached, the chat remains usable and simply omits the welcome. The current implementation waits for this bounded request before constructing the chat cubit; a future improvement may load chat immediately and retrieve configuration in the background.


## Backend conversation behavior boundary (17 December 2026)

Doctor/pharmacy follow-up context and calendar-week/month interpretation are resolved by Django. The Flutter client persists and renders the resulting messages; it does not own healthcare intent resolution or schedule lookup.


## Backend conversation behavior boundary (17 December 2026)

Doctor/pharmacy follow-up context and calendar-week/month interpretation are resolved by Django. The Flutter client persists and renders the resulting messages; it does not own healthcare intent resolution or schedule lookup.


## Backend conversation behavior boundary (17 December 2026)

Doctor/pharmacy follow-up context and calendar-week/month interpretation are resolved by Django. The Flutter client persists and renders the resulting messages; it does not own healthcare intent resolution or schedule lookup.

## Known Flutter Web rendering issue — 17 December 2026

Chrome previously rendered the app successfully, then showed a blank screen during a later development run. The latest local test again displays the conversation, but some characters in schedule/appointment text appear as empty square glyphs and digits have unusual spacing. The raw Markdown retrieved from Django contains the expected date, time, and punctuation characters. The defect is currently under investigation in the Flutter rendering path; inspect Markdown text styles, font fallback, letter spacing, Unicode dash/list handling, and appointment-card/timestamp styles. The exact cause is not confirmed. Do not change correct backend Markdown solely to mask a client rendering defect. Verify both Chrome and Android after any fix.


## Navigation and application shell (20 December 2026)

The application is intentionally **chat-first** and does not provide a traditional home/overview dashboard. The bottom navigation order is **Chat → Services → Status → Notifications**. Chat is the default destination. Services provides searchable service cards and category filters; available appointment booking is accessible from the conversational Booking action and Services. Status contains Active and History appointment views and displays a badge for active appointments. Notifications has an inbox destination, but unread-count badges are not connected because a notification data source/API is not implemented.

The authenticated shell uses a two-row header. The first row contains the account avatar/name and a direct Settings shortcut; the avatar menu provides Profile and Logout. The second row shows the current section title. On Chat, the Chat title shares that row with **New Chat**, **History**, and **Copy Conversation** actions. The Chat header does not contain an appointment-booking shortcut.

There are two distinct branded transition screens. The **initial splash** appears at app launch while the saved authentication session is restored. If a valid session exists, the app proceeds directly to Chat. After a successful interactive login, a separate brief **post-login transition** appears before automatically opening Chat. This transition is not interactive and is not a home dashboard.

Indonesian chat date labels use abbreviated Indonesian weekdays/months and 24-hour time. Developer Settings are available only in debug builds and provide a persisted backend URL override, Localhost/Android Emulator/LAN presets, a connection test, and build information. The settings page uses clearly separated, vertically spaced sections to remain usable on mobile. Build-time defaults use `--dart-define=APP_ENV=development` and optionally `--dart-define=API_BASE_URL=...`; release builds cannot enable developer mode.

## Development backend address on the login screen

In development builds, the login screen provides an editable server-address combo box. The selected address is saved and applied to the shared API client before the login request. Presets are:

- `http://192.168.56.1:8000` — default PC host address (as configured for this development setup).
- `http://10.0.2.2:8000` — Android emulator host bridge.
- `http://127.0.0.1:8000` and `http://localhost:8000` — local host / Flutter Web.

For a physical Android device, use an IP address reachable from the phone over the same network. Start Django with `python manage.py runserver 0.0.0.0:8000`. If the phone cannot connect, check the PC's active network IPv4 address and Windows Firewall. Android builds using plain HTTP must also allow cleartext traffic in the native Android application manifest.
