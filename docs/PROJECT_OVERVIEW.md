# MedChat — Project Overview

## 1. Vision

**A universal, server-driven conversational application platform.**

MedChat aims to provide one reusable Flutter client that can support different business applications. A business should primarily introduce a new experience by implementing backend capabilities, business rules, workflows, UI descriptions, and configuration—not by building a new set of Flutter screens for every business case.

Conversation connects users to application capabilities. Not every interaction needs to be a chatbot question and answer: the server may present a form, schedule, selection list, card collection, or another supported GENUI component. Users may respond through natural language or direct interaction.

## 2. Guiding principles

1. **Server-driven experience:** the server determines business-specific experiences and describes supported UI components.
2. **Generic Flutter runtime:** Flutter renders supported components, applies configuration, collects events, and provides native capabilities.
3. **Backend-owned business logic:** business rules, authorization, validation, workflow state, and action execution remain server-side.
4. **AI as coordinator:** AI interprets natural language and extracts parameters; it is not the business rules engine.
5. **User agency:** users can inspect options and accept, reject, modify, or redirect them.
6. **Flexible workflows:** workflows may be sequential, conditional, revisitable, or interrupted by a change in user intent.
7. **Provider neutrality:** client contracts and application behavior should not depend on a specific backend, authentication provider, or model vendor.
8. **Offline-first continuity:** local data and pending work remain useful offline, while the backend remains authoritative for business state.

## 3. Current repository layout

```text
med-chat/
├── med_chat/                 # Flutter client and Widgetbook
├── backends/
│   └── django_chat/          # Django modular-monolith backend
└── docs/                     # Project guides and platform specifications
```

Backend service directories follow `{technology}_{service}` naming. Django is the first implementation, not a permanent requirement for the client architecture.

## 4. Current implementation status

### Flutter client

- Flutter application with GoRouter and a persistent bottom navigation shell.
- Chat-first navigation with Chat, Services, Status, and Notifications destinations; Profile is accessed from the account menu rather than the bottom navigation.
- Cubit-based state management.
- Drift local persistence for authenticated chat, with the local database remaining the UI-facing source of truth.
- Persistent nullable `replyTo` association on local messages, allowing assistant responses to remain paired with their originating user messages after synchronization and app restart.
- JWT-backed login and Django conversation/message integration through a local-first `ChatCoordinator`.
- Multi-conversation history, session selection, new-session creation, and individual session deletion.
- Long-running request state, typing indicator, responsive message list, and transient per-conversation AI error display.
- A2UI/GENUI exploration, a native DoctorCard component, UI Playground, and a separate Widgetbook application.

### Flutter chat integration and idempotent submission (12 December 2026)

The authenticated Chat page constructs a `DriftChatRepository`, a `RemoteChatDataSource` using the shared `ApiClient.dio`, a `RemoteChatRepository`, and a `ChatCoordinator`. The coordinator implements `ChatRepository` and is injected into `ChatCubit`.

For a user message, the client:

1. Generates a cryptographically secure RFC 4122 UUID v4 in `ChatCubit`.
2. Persists the message and its `client_message_id` in Drift before the network request.
3. Resolves the local conversation's remote ID, creating a Django conversation if no mapping exists.
4. Posts the USER message and its client UUID to Django.
5. Fetches the remote transcript after processing and matches the USER message by `client_message_id`, not by message text.
6. Reads the ASSISTANT response and its server-provided `reply_to` UUID, resolves that UUID to the stable local USER message identity, and persists the association in Drift.
7. Renders messages grouped by the explicit reply association; older/unlinked records retain a compatibility fallback.

Django enforces uniqueness for `(conversation, client_message_id)`. A repeated completed request returns the original USER message, an active request returns HTTP 202, and a payload mismatch returns HTTP 409. Failed messages can be retried using the original UUID. If a duplicate is still processing, Flutter polls the transcript rather than starting another inference request.

Conversation and message reads remain local through the coordinator. Per-message idempotency and persistent USER-to-ASSISTANT reply correlation are implemented, but this is not yet a complete offline synchronization engine. A chat-specific `ChatSyncService` persists and retries pending messages and deletion tombstones sequentially on chat initialization, connectivity restoration, app resume, and relevant operations. A continuously scheduled worker while the app is terminated, a general-purpose operation queue, and complete incremental remote-history reconciliation remain open work.

The user confirmed a successful login and basic message-response exchange. The deterministic and AI/Gemma paths have separate test coverage; this documentation does not claim that every possible AI-required prompt is semantically validated.


### Chat-first application experience (20 December 2026)

MedChat intentionally does not use a conventional home/overview dashboard. Chat is the default primary experience and the bottom navigation is **Chat → Services → Status → Notifications**. Services is the discovery/entry point for available service workflows; Status presents ongoing and historical activity; Notifications is the notification inbox. Appointment booking remains available from the conversational booking action and Services, rather than from a global booking shortcut.

The app has two distinct branded, non-interactive splash/transition experiences: (1) the initial launch splash while the saved authentication session is restored, and (2) a brief post-login transition after a successful interactive login. The latter automatically routes to Chat; it is not a welcome dashboard. A returning authenticated user proceeds from the initial splash directly to Chat.

The authenticated shell uses a two-row header. The first row contains the account avatar/name and a direct Settings shortcut; the avatar menu contains Profile and Logout. The second row shows the active destination title. On Chat, that same row also contains New Chat, History, and Copy Conversation actions. Status has Active and History tabs and an active-appointment count badge. Notification unread counts are not available until a notification data source/API is added.

Developer Settings are available only in Flutter debug builds. They expose a locally persisted backend base-URL override, Localhost/Android Emulator/LAN presets, a connection test, and build configuration information. Build-time defaults use `APP_ENV` and `API_BASE_URL` Dart defines; release builds cannot enable the developer environment. The settings page groups these controls into spaced sections for mobile readability.

### Django backend

- Django + Django REST Framework modular monolith.
- Built-in Django User credentials mapped to a separate application `Account` through `AuthIdentity`; no custom Django User model is used.
- SimpleJWT login and refresh endpoints.
- Account-scoped Conversation and Message APIs.
- `BaseResponder` abstraction with `SimpleResponder` and `GemmaResponder`.
- Deterministic NLU-first routing through `apps.chat.nlu` and `ConversationCoordinator` in `apps.chat.coordination`.
- Rule-based handling for greetings, recognized date/time requests, and recognized doctor-availability requests; unsupported/unknown inputs fall back to the configured responder.
- Gemma 4 E2B served locally through LiteRT-LM's OpenAI-compatible API; Flutter communicates with Django, not directly with LiteRT-LM.

### Healthcare domain foundation

The `apps.healthcare` Django app contains facility, department, doctor, doctor-assignment, medical-specialty, doctor-schedule, and appointment domain models. A seed command creates demonstration facilities, departments, doctors, assignments, and schedules for November and December 2026.

Doctor specialties are normalized into `MedicalSpecialty` records. A `DoctorAssignment` references a specialty, allowing a doctor to have different specialties at different facilities/assignments. A backend availability service queries matching doctors and schedules and accounts for confirmed appointments. The first NLU implementation can recognize a subset of doctor-availability requests, extract specialty/date/facility parameters, and invoke this service directly. Requests that miss the configured rules still use the AI fallback. The service remains the source of truth for availability.

The first appointment-booking slice is implemented: authenticated specialty, doctor, availability, appointment create/list, and cancellation APIs; 30-minute configurable slots; transactional assignment locking and account-scoped idempotency; a Flutter GENUI component catalog; local Drift persistence; and Ongoing Active/History integration. Conversational chat integration is also implemented for the appointment paths currently supported: a booking-intent response displays one compact Booking action that opens the existing booking dialog; successful booking/cancellation operations are appended as appointment event cards; and cancellation intent can request active appointment choices. Appointment booking remains available through the conversational Booking action and the Services destination; there is no appointment-booking action in the Chat header or Status page. This is still a feature-scoped implementation, not a general workflow engine or arbitrary server-driven GENUI runtime. PostgreSQL concurrency verification, detail/reschedule flows, payments, and broader workflow state remain outstanding.

### Deterministic calendar and doctor-availability ranges

Django supplies Gemma with current date/time context in `Asia/Jakarta`. Recognized date/time requests can also be answered directly from Django's clock. Doctor availability accepts a specific date, a Monday–Sunday calendar week (`minggu ini` / `minggu depan`, `this week` / `next week`), or a calendar month (`bulan ini` / `bulan depan`, `this month` / `next month`). Month extraction handles year rollover and calendar month length. The coordinator searches each date in the requested range, clamps a current-month range to today, and presents the nearest available day with its schedule intervals plus a list of other available days.

The explicit month-range follow-up takes precedence over an earlier week context. The demonstration schedule fixture currently ends on 31 December 2026, so a January 2027 search returns no availability unless January schedules are added. Week/month support is implemented for doctor-availability queries; arbitrary user-defined date intervals and all natural-language calendar phrasings are not supported. Questions that miss deterministic rules can still reach Gemma and may receive incorrect calendar answers.


## 5. Responsibility boundaries

| Concern | Owner | Notes |
|---|---|---|
| Presentation and local interaction state | Flutter | Renders chat and supported UI; owns transient UI state. |
| Local chat persistence | Flutter/Drift | User messages, client-generated idempotency UUIDs, and nullable reply associations are persisted locally. Manual retry reuses the same UUID; durable automatic retry and full synchronization are not implemented. |
| Authentication validation and account ownership | Backend | JWT identifies the application account. |
| Healthcare data and availability rules | Backend | Django models/services are authoritative. |
| Intent routing | NLU engine + conversation coordinator | Deterministic rules handle supported patterns first; unknown or unsupported requests fall back to AI. |
| AI inference | Provider adapter | Gemma is current; another provider can replace it behind the responder boundary. |
| Workflow/action execution | Backend | Target architecture; not yet implemented as a general engine. |
| Server-driven UI | Backend contract + Flutter renderer | Exploration/specification exists; full live runtime integration is pending. |

## 6. Current AI request flow

For Account chat:

1. Flutter submits a USER message to Django.
2. Django persists the USER message and prepares recent conversation history.
3. `ConversationCoordinator` sends the latest USER message to `NLUEngine` before creating an AI responder.
4. Recognized greetings and date/time questions are answered deterministically. Recognized doctor-availability requests use extracted parameters, Python-side date validation, and the healthcare availability service. Pharmacy-hours requests use the configuration-backed `pharmacy_directory` setting; context is retained across follow-up weekday questions and switches between doctor and pharmacy tasks.
5. If no deterministic route handles the message, the coordinator invokes the responder factory selected through `AI_PROVIDER`; the full prepared conversation history is passed to the AI responder.
6. Django persists the assistant response when processing succeeds.
7. Flutter refreshes conversation messages and displays the response.

The current responder returns plain text. The NLU rules are intentionally limited and do not replace AI for open-ended conversation. A provider-neutral structured AI response contract, general action registry, and workflow orchestration are future work.

## 7. AI response evaluation and performance measurement

A development-only integration/evaluation runner (`test_ai_responses.py`) now drives named prompt/conversation cases through `ConversationCoordinator`, not directly through `get_responder()`. It therefore measures the real NLU-first routing decision. The runner wraps the responder factory: it records **NLU** when the coordinator returns without invoking that factory, and **AI** when the configured responder is invoked. The source indicator is shown for each case and in the final compact table. Unlike isolated Django unit/API tests, the runner uses Python's `unittest.TestCase` so Healthcare ORM queries can access the configured application database and its injected development data. It remains separate from the tests using Django's isolated test database.

The evaluation report includes:

- Hardware context: CPU, logical processor count, installed memory, detected GPU, and operating system.
- Per-case source: NLU or AI.
- Per-case elapsed time and actual AI responder inference time.
- Provider-reported input, output, and total tokens when available.
- Total token throughput (`input + output tokens` divided by AI inference duration).
- A compact final table with per-case rows and average/aggregate rows.

The current 11-case run on 3 December 2026 passed all 11 cases. Five cases (45.5%) were handled without invoking AI; six invoked AI. Aggregate AI inference was 345.94 seconds, compared with 608.25 seconds in the earlier 9-AI-case baseline, an observed reduction of approximately 43.1%. This comparison is an application-level evaluation result; it is influenced by routing, input/output token counts, and the measured prompts, and should not be interpreted as a controlled model-runtime benchmark.

Token counts are provider-reported values, not estimates based on character or word counts. The runner displays `--` when a token or timing value is unavailable or no AI inference occurred. `TOK/s` is total reported tokens (input plus output) divided by measured AI inference duration; it is not LiteRT-LM's decode-only benchmark speed. Keep application-level evaluation results separate from raw `litert-lm benchmark` results. See [Conversation Coordination and NLU](backends/django_chat/CONVERSATION_COORDINATION.md) for source semantics and remaining rule-coverage gaps.

## 8. Verification snapshot

The latest recorded backend verification for the healthcare and AI-context work:

- `python manage.py check` completed without issues.
- `python manage.py seed_healthcare` created/updated 3 facilities, 11 departments, and 10 doctors with schedules covering 1 November–31 December 2026.
- `python manage.py test apps.healthcare` passed 10 tests in the earlier healthcare verification.
- The complete Django test suite passed 35 tests in an earlier recorded full-suite run.
- On 17 December 2026, the developer ran the focused doctor-schedule/NLU regression command across `test_doctor_schedule_presentation`, `test_doctor_availability_phrasing`, `test_coordinator_next_available`, and `test_nlu_engine`: **46 tests passed**. This was a focused run, not a full-suite run.
- In the 3 December 2026 session, `python manage.py test apps.chat` passed 26 tests.
- The dynamic calendar context function returned the expected current/next-week ranges in Django shell in the earlier verification.
- The 3 December NLU/AI evaluation passed 11/11 cases; five routed to NLU and six to AI, with 345.94 seconds of aggregate AI inference.
- Mobile testing showed that Gemma can still return an incorrect next-week date when the phrasing reaches AI. Broader deterministic calendar coverage remains incomplete.

These are development verification results, not production certification. Rerun tests against the exact submitted checkout.

## 9. Planned, not yet implemented

- Expand deterministic calendar/date-time NLU coverage for current-date phrasing variants, weekdays in an already-selected week, and arbitrary explicit date ranges.
- Add facility discovery as separate intents: list all registered facilities without carrying over doctor context, or list facilities supporting an explicitly named specialty. These responses should list facilities only, not doctor schedules.
- Provider-neutral structured AI response contract.
- General action registry and secure action executor.
- General workflow engine and workflow instance persistence.
- General-purpose GENUI rendering and structured component events beyond the first appointment-booking workflow.
- Production appointment hardening, detail/rescheduling, payments, notifications, and PostgreSQL concurrency validation.
- A continuously scheduled background worker while the app is terminated, a general-purpose operation queue, and complete incremental remote-history reconciliation.
- PostgreSQL concurrency validation and processing-lease hardening for simultaneous idempotent submissions.
- Automatic token refresh and expired-session recovery.
- Production deployment, privacy, security, and clinical-safety hardening.

### Known SQLite concurrency limitation

The simultaneous first-submission scenario using the same `client_message_id` currently fails in the SQLite test environment with `database table is locked`. Sequential replay, payload-conflict, failed-message retry, and duplicate-during-processing scenarios have passed. Do not treat simultaneous initial creation as verified; revisit row locking, unique-constraint conflict handling, and concurrent integration tests after migration to PostgreSQL.

## 10. Non-goals for the current stage

- Building every business-specific screen directly in Flutter.
- Allowing arbitrary server-supplied executable code in the client.
- Giving an LLM unrestricted database access or execution authority.
- Requiring an LLM call for every button tap or deterministic transition.
- Treating the current prototype as production-ready healthcare software or using it with real patient data.

## 11. Documentation

- [Repository README](../README.md)
- [Documentation Index](README.md)
- [Development Roadmap](DEVELOPMENT_ROADMAP.md)
- [Flutter Client Guide](med_chat/README.md)
- [Django Backend Guide](backends/django_chat/README.md)
- [Healthcare Domain Guide](backends/django_chat/HEALTHCARE.md)
- [Conversation Coordination and NLU](backends/django_chat/CONVERSATION_COORDINATION.md)
- [Platform Specifications](platform/README.md)

## 12. Modular prompt assembly (4 December 2026)

The Gemma responder now uses a Prompt Builder to assemble its final system instruction from nine Markdown modules in `backends/django_chat/config/prompts/`. The modules separate core identity, scope, clarification, language/style, identity rules, calendar rules, safety, rule priorities, and main principles.

The runtime path is conditional: deterministic NLU responses can return directly. When final AI generation is required, Prompt Builder assembles the core prompt, then the responder adds dynamic date/time context, optional task context, and conversation history before calling Gemma. The AI intent-detection and availability-extraction prompts remain separate at this stage.

This makes prompt maintenance and category-specific refinement easier. It does not yet reduce input tokens because all nine modules are loaded for every final AI response. The original monolithic prompt remains available as a reference/fallback until content equivalence is reviewed. See the [Django Chat Backend Guide](backends/django_chat/README.md#modular-system-prompt-and-prompt-builder).
## 13. NLU classifier and mobile verification (8 December 2026)

The NLU work now includes a supervised intent classifier built with scikit-learn. The training pipeline uses TF-IDF features and Logistic Regression, with separate training and evaluation CSV files. The latest recorded training run contained 293 training examples and 50 held-out evaluation examples across five labels (`AI_REQUIRED`, `DATE_TIME`, `FIND_AVAILABLE_DOCTORS`, `GREETING`, and `OUT_OF_CONTEXT`). It achieved 50/50 correct predictions (100.00%) against the current evaluation set, above the configured 90% development threshold.

This score describes only the fixed evaluation set. It does not establish 100% accuracy on new user messages. Confidence values are model scores, not calibrated probabilities of correctness. Continue evaluating fresh, independently written utterances before changing confidence thresholds or declaring the classifier production-ready.

The `Intent` enum was expanded to include `AI_REQUIRED` and `OUT_OF_CONTEXT`, resolving the classification-to-enum mismatch encountered during response testing. The AI-required path remains the fallback for requests that need a generated natural-language response; deterministic paths should continue handling supported simple requests without invoking Gemma.

The application was also exercised from a physical mobile phone against the Django backend on the development machine. The user reported that the interaction felt very responsive after the NLU work. This is a qualitative end-to-end verification, not a measured latency benchmark. In the current local setup, the mobile client reaches Django over the local network; the LiteRT-LM/Gemma service remains local to the development machine and should not be exposed directly to the phone or public network.

### Development-console logging

The chat request logs were simplified to make the processing path easier to inspect. The desired console presentation is:

- Light cyan/blue for the incoming question line (`[CHAT] ------- Question : ...`).
- Green for an NLU-generated reply label (`[CHAT] [NLU]`).
- Yellow for an AI/Gemma-generated reply label (`[CHAT] [AI]`).
- Red for errors; other diagnostic lines retain the terminal's default color.

The concise reply timing line is `[CHAT] [NLU] Reply in ... secs` or `[CHAT] [AI] Reply in ... secs`. The question log replaces the previous request-received line. The verbose history-prepared, coordinated-response-generated, and message-exchange-completed lines were removed from the preferred console view; the overall request-finished duration can remain as a separate request diagnostic.

These are developer-console diagnostics, not a substitute for structured production observability. Avoid logging credentials, tokens, or sensitive patient information. If question text is logged during development, treat the console output as potentially sensitive.


## 14. Application configuration and localized welcome (9 December 2026)

The Django backend now includes an `apps.configuration` application with `AppSetting` and `LocalizedContent` models, serializers, a public read-only view, URL routing, and a `seed_configuration` management command. The endpoint is `GET /api/configuration/` and accepts a `language` query parameter. Its response separates global `settings` from language-specific `content`; the initial localized content includes `welcome_message` for `id` and `en`.

The Flutter client uses its locally saved language preference to request the matching welcome content. `RemoteConfigurationDataSource` parses the localized content, and `ChatPage` passes it to `ChatCubit`. The welcome is a transient assistant UI message only: it is not persisted as a chat message and is not sent to the AI responder. Existing conversations containing messages remain unchanged. Configuration retrieval has a short timeout and failure is non-fatal, allowing chat to continue without a welcome message.

The implementation is intentionally narrower than the target configuration platform. Server-driven theme/branding, configuration versioning, local configuration caching, and a configuration administration interface are not part of this checkpoint.


## Persistent message reply association (12 December 2026)

Django `Message.reply_to` is a nullable self-referencing foreign key. When the coordinator successfully creates an ASSISTANT response, the message is linked to the USER message that initiated that response. `MessageSerializer` exposes `reply_to` as a read-only UUID. Flutter parses the field, resolves it to the stable local message ID, persists it in the nullable Drift `replyTo` column (schema v7), and uses the relationship when grouping messages. New online and offline-synchronized exchanges were verified to return the correct UUID relationship through the API and remain paired after an application restart. Older records may remain unlinked. See [Persistent Reply Association](CHAT_MESSAGE_REPLY_ASSOCIATION.md).

## Current context-manager implementation (16 December 2026)

The initial backend context-manager slice is implemented: task continuation, partial entity updates, doctor/pharmacy task switching, reset detection, task timestamps/expiration, and doctor-entity provenance. Manual testing confirmed Cardiology retention across a date follow-up, pharmacy context retention across a weekday follow-up, and switching back to General Practice availability. The developer reported 9 passing context-switching tests and 2 passing pharmacy-service tests. Broader task coverage and lifecycle behavior remain future work; see [Conversation Context Manager Next Phase](CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md).

Pharmacy opening hours are currently stored as JSON in `AppSetting` rather than a normalized pharmacy model. The bundled seed records are fictional demo data and must be replaced with verified records before production use. See [Pharmacy Data Setup](backends/django_chat/PHARMACY_DATA_SETUP.md).

## 15. Conversation context and facility-discovery boundary (17 December 2026)

`ConversationContextManager` is now implemented as a domain-light backend component. The current slice supports doctor-availability and pharmacy-hours continuation, partial entity updates, task switching, explicit reset detection, timestamps/expiration, and doctor-entity provenance. It is not a general workflow engine and does not imply that every future task family is supported.

Facility discovery remains a separate planned capability. A general request for available clinics/hospitals should list all registered facilities without inheriting the current specialty/date. A specialty-qualified request should list facilities supporting that specialty, still without doctor names or appointment schedules. Neither behavior should be implemented by replaying the previous doctor-availability response.

## Current regression issues — 17 December 2026

- **Flutter Web/Chrome text rendering:** the app now starts and displays chat in Chrome, but some characters render as empty square glyphs and digits/spacing in schedule text appear abnormal. The raw Django Markdown inspected during manual testing contains the expected characters. The defect is therefore currently localized to the Flutter rendering path as an investigation hypothesis; font fallback, letter spacing, Unicode punctuation, Markdown list rendering, and appointment-card/timestamp styles still need inspection. The exact cause is unconfirmed.
- **Cancellation NLU coverage:** `saya mau batalkan` is recognized and returns active appointment cancellation choices. The informal phrase `saya mau batalin booking` is not currently recognized and falls through to doctor selection. Add informal Indonesian and mixed-language examples, prioritize cancellation routing over doctor selection, and add coordinator regression tests.

Do not mark either issue resolved until the Chrome rendering and NLU regression tests pass and the flows are manually verified. Android booking behavior must remain intact.


## Applications and backend boundary

MedChat has two distinct client applications:

- **Patient application (`med_chat/`)**: Flutter, offline-first, and focused on patient conversations and healthcare workflows.
- **Web administration (`med_chat_admin/`)**: React/Next.js with TypeScript, focused on staff-facing administration and configured for static export.

Both clients use the Django/DRF backend. The web administration client communicates through `backends/django_chat/web_admin_api/`, a centralized, frontend-independent API layer. It exposes versioned JSON metadata and permission-checked operations while leaving domain models, validation, and business rules in their owning Django apps.

The React frontend does not access the Django database directly and does not contain a second backend. Django remains authoritative for authentication, authorization, validation, and persistence.

See [Web Admin Architecture](WEB_ADMIN_ARCHITECTURE.md) for the detailed design.
