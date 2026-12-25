# MedChat — Development Roadmap

This roadmap distinguishes verified work from proposed architecture. It records the implementation state reached for the current development submission; future platform capabilities remain explicitly separated from delivered behavior.

## Completed foundation

### Project and Flutter client

- Flutter app structure, GoRouter navigation, and persistent bottom navigation.
- Chat, Ongoing, Actions, and Profile destinations.
- Authenticated Account login through Django JWT; the Demo Account path has been removed from the current chat workflow.
- Cubit-based state management.
- Drift-backed local chat persistence with `ChatCoordinator` composing local Drift storage and the remote Django repository.
- Persistent USER-to-ASSISTANT reply association in Drift schema v7, including offline-sync reconciliation and stable message pairing after app restart.
- Dio networking, JWT token storage, and account chat integration.
- Multi-session conversation history, session selection, new-session creation, and individual session deletion.
- Per-conversation sending state and protection against stale asynchronous selection results.
- Typing indicator, responsive message list, and transient conversation-specific AI error display with expandable technical details.
- A2UI/GENUI exploration, DoctorCard, UI Playground, and separate Widgetbook app.

### Django authentication and chat

- Django/DRF modular-monolith service.
- Built-in Django User credentials mapped to application Account/AuthIdentity; no custom Django User model.
- SimpleJWT login and refresh endpoints.
- Account-scoped Conversation and Message APIs.
- Persistent nullable `Message.reply_to` self-reference, read-only in the API serializer and assigned to generated ASSISTANT responses.
- USER/ASSISTANT/SYSTEM message roles and backend ownership restrictions.
- Sequential per-account conversation session numbers and initial title generation.
- `BaseResponder`, `SimpleResponder`, and local `GemmaResponder` integration.
- Rule-based NLU package (`models.py`, `rules.py`, `entity_extractors.py`, and `engine.py`).
- `ConversationCoordinator` routes recognized deterministic intents before invoking the AI responder; greetings, supported date/time questions, and a subset of doctor-availability requests can avoid model inference.
- AI remains the fallback for unknown/unsupported messages and open-ended conversation.

### Local AI integration

- Gemma 4 E2B imported and served locally through LiteRT-LM.
- Django calls the local OpenAI-compatible inference endpoint; Flutter calls Django only.
- Provider/model/URL/timeout/system prompt are configured through Django settings and environment variables.
- Django supplies dynamic `Asia/Jakarta` date/time context to Gemma.
- The initial availability implementation was model-led; the current coordinator uses NLU rules and entity extraction first for recognized requests, then calls Django's healthcare availability service. Unsupported or unrecognized wording can still fall back to AI.

### Healthcare domain foundation

- `apps.healthcare` includes HealthcareFacility, Department, Doctor, DoctorAssignment, MedicalSpecialty, DoctorSchedule, and Appointment models.
- Medical specialties are normalized into a separate table and referenced by DoctorAssignment.
- Admin registrations support facility, department, doctor, assignment, specialty, schedule, and appointment management.
- `seed_healthcare` creates 3 facilities, 11 departments, 10 doctors, assignments, and schedules for 1 November–31 December 2026.
- Availability service filters doctors by specialty/facility/date and accounts for confirmed appointments.
- Availability service and model behavior have 10 passing healthcare tests.

### Calendar context and deterministic date/time routing

- Django supplies current date/time context in `Asia/Jakarta`; recognized date/time phrases can be answered without invoking Gemma.
- Doctor availability supports specific dates, Monday–Sunday calendar weeks, and full calendar months in Indonesian and English.
- Month range extraction handles December-to-January rollover and varying month lengths. The coordinator searches each date, clamps a current-month range to today, and presents the nearest available date plus other available dates.
- Explicit month selection overrides a previous week range during a follow-up.
- **Known coverage gap:** some current-date wording still routes to AI; named weekday follow-ups may need stronger context-aware date resolution, and arbitrary explicit date intervals remain future work.
- The demo healthcare schedules currently end on 31 December 2026; future-period searches require schedule data for those dates.

### Performance baseline and AI response evaluation

- Local LiteRT-LM CPU/GPU/thread/speculative-decoding experiments are recorded in `docs/performance/medchat_local_llm_performance_baseline.md`.
- The recorded default CPU configuration produced the best measured decode speed in those experiments.
- No permanent runtime tuning change was selected.
- The development evaluation runner now sends each case through `ConversationCoordinator`, so it measures whether the response was handled by NLU or required the configured AI responder.
- The runner uses Python `unittest.TestCase` so Healthcare ORM queries can use the configured application database and its injected development data; it is separate from Django's isolated unit/API test suite.
- Selected-case progress displays the current position within the selected subset (for example, `(2 of 4)`) while preserving original case numbers.
- The runner reports CPU, logical processor count, RAM, detected GPU, and OS so results can be compared across machines.
- Per-case reporting shows a green `NLU` or yellow `AI` source indicator, total duration, actual AI inference duration, provider-reported input/output/total tokens, and total token throughput in a compact summary.
- Missing token/timing values and NLU token fields display as `--`.
- Application-level evaluation throughput is kept distinct from LiteRT-LM's raw prefill/decode benchmark metrics.

### Conversation context and pharmacy-hours MVP (16 December 2026)

- Implemented the first reusable context-resolution slice for continuing tasks, merging changed entities, switching task families, reset detection, task timestamps/expiration, and doctor-entity provenance.
- Doctor availability retains specialty when a follow-up changes only the date (for example, `Kalau Jumat?`).
- Pharmacy-hours requests switch away from doctor availability; weekday follow-ups retain pharmacy context; a later doctor request switches back.
- Added a configuration-backed multi-pharmacy directory using `AppSetting` key `pharmacy_directory`; no healthcare model migration was introduced.
- Added `seed_pharmacies` with three fictional demo pharmacies and distinct weekly hours. The demo records must be replaced with verified data before production use.
- Developer-reported focused verification: 9 tests in `apps.chat.tests.test_pharmacy_context_switching` and 2 tests in `apps.healthcare.test_pharmacy_services` passed. Manual cross-domain conversation testing also passed.
- Remaining pharmacy limitations include pharmacy selection by name, real-time open-now guarantees, public-holiday overrides, and overnight intervals crossing midnight.

### React Web Admin foundation — 25 December 2026

- Replaced the planned Flutter Admin direction with a React/Next.js + TypeScript web Admin in `med_chat_admin/`; the Flutter patient application remains in `med_chat/`.
- Added a centralized Django app at `backends/django_chat/web_admin_api/`, renamed from the earlier `django_flutter_admin` integration. It is intended to remain frontend-independent.
- The Admin API provides staff username/password login, session restoration, metadata discovery, permission-checked model list/detail/create/update/delete endpoints, and registered custom-form submission.
- The initial React foundation includes login/session restoration, metadata-driven navigation, a dashboard overview, and searchable/paginated model tables.
- Next.js is configured for static export so the production frontend can be served as static assets; the browser communicates directly with the Django REST API.
- This is a foundation milestone, not full Admin feature completion. Generic create/edit/delete forms, relationship selectors, uploads, advanced filtering, and workflow-specific screens remain future work.
- The React production build and full Django runtime/API integration suite have not yet been verified as part of this milestone. Validate them in the target development environment before deployment.

## Verification snapshot

Recorded results from the current development work (dates are shown per check; these are development results, not release certification):

| Check | Result |
|---|---|
| `python manage.py check` (3 Dec 2026) | No issues reported |
| `python manage.py test apps.chat` (3 Dec 2026) | 26 tests passed |
| Focused doctor schedule/NLU regression suite (17 Dec 2026) | 46 tests passed across four named test modules |
| `test_ai_responses.py` coordinator evaluation (3 Dec 2026) | 11/11 cases successful; 5 NLU, 6 AI; 345.94 seconds aggregate AI inference |
| Earlier AI evaluation baseline | 9 AI-invoked cases; 608.25 seconds aggregate inference |
| Observed inference reduction | 262.31 seconds (approximately 43.1%) in the latest evaluation comparison |
| `python manage.py seed_healthcare` (earlier verification) | 3 facilities, 11 departments, 10 doctors created/updated |
| `python manage.py test apps.healthcare` (earlier verification) | 10 tests passed |
| `python manage.py test` (earlier full-suite verification) | 35 tests passed |
| `build_datetime_context()` in Django shell (earlier verification) | Correct calendar boundaries for 1 December 2026 |
| Mobile calendar question | Incorrect Gemma date answer has been observed when the question reaches AI; unresolved |

Rerun the checks against the exact submission checkout. The results above are not a substitute for CI or production validation.

## Current stage and next priorities

### Conversation Context Manager — initial slice implemented

The backend `ConversationContextManager` now resolves supported task continuation, entity updates, task switching, explicit resets, and context expiration. The verified task families are doctor availability and pharmacy hours. Keep this component separate from NLU classification and domain services; do not treat it as a general workflow engine. See [Conversation Context Manager](CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md) for implementation boundaries and remaining acceptance work.

### 1. Expand deterministic NLU coverage

- Add tests and rules for current-date phrases that currently fall through to AI.
- Add facility-discovery intents: list all registered facilities independently of active doctor context, and list facilities filtered by an explicitly named specialty. Do not include schedules in these facility-list responses.
- Add a dedicated list-available-specialties intent backed by Healthcare data.
- Extend deterministic doctor-availability date handling for weekday follow-ups within a selected week and arbitrary explicit ranges.
- Add explicit positive/negative tests and improve semantic assertions in the AI evaluation cases.

### 2. Continue AI response evaluation across hardware

- Keep the same named cases, system prompt, model, and inference configuration when comparing devices.
- Track NLU/AI routing share alongside AI inference, tokens, and throughput.
- Compare the routing effect separately from model-runtime effects; use repeated runs for reliable hardware conclusions.
- Keep raw LiteRT-LM benchmark measurements separate from application-level coordinator measurements.

### 3. Verify live healthcare availability through mobile

- Test specialty extraction for General Practitioner, Cardiologist, Pediatrician, and other seeded specialties.
- Test relative dates and explicit dates.
- Verify facility filtering and confirmed-appointment subtraction.
- Add coverage for ambiguous/missing specialty/date and unsupported specialties.
- Confirm model output never adds doctors or times absent from service data.

### 4. First appointment-booking workflow — implemented in the current development slice

- Configurable 30-minute appointment slots.
- Authenticated specialty, doctor, availability, appointment create/list, and cancellation APIs.
- Doctor-level locking, cross-assignment overlap checks, and account-scoped idempotency keys.
- Flutter booking UI using a server-supplied, versioned component description and an allowlisted GENUI renderer.
- Local Drift appointment persistence and Ongoing Active/History integration, including derived expiry.
- Conversational booking initiation: a recognized booking request produces a single compact Booking action that opens the existing booking dialog; it does not add a separate Status action or embed a full calendar in the chat bubble.
- Booking and cancellation event cards are appended to chat history; earlier event cards remain unchanged. Cancellation intent can return active appointment choices with per-appointment cancellation actions.
- The standalone calendar/toolbar booking entry point remains supported.

Remaining booking work:
- Verify booking concurrency on PostgreSQL; SQLite does not provide equivalent row-lock semantics.
- Add appointment detail/reschedule flows and production scheduling policies.
- Expand conversational appointment intent coverage and add resumable cross-session workflow state.
- Add payment and notification integrations only when their requirements are defined.

### 5. Stabilize chat request lifecycle

- Client-generated UUID v4 and server-side per-conversation message idempotency are implemented.
- Continue improving failed-inference UX and durable recovery after process termination.
- Evaluate token refresh and expired-session recovery.
- Revisit simultaneous first submissions, row locking, and unique-constraint conflict handling after migration to PostgreSQL.

### 6. Continue platform implementation incrementally

- Finalize provider-neutral AI response contract.
- Introduce action registry/executor with backend authorization and validation.
- Implement workflow definitions and instances.
- Extend the feature-scoped GENUI processor/catalog into a reusable protocol and component system.
- Integrate the general A2UI message processor if the chosen package contract remains suitable.
- Add server-driven branding/theme configuration when needed.

## Deferred topics

- Multi-tenant/customer deployment topology.
- Production healthcare compliance, privacy, and clinical safety.
- Authentication-provider migration/linking and multiple simultaneous providers.
- Broad native widget catalog beyond demonstrated requirements.
- Separate AI microservice; retain the current Django modular-monolith boundary until independent deployment/scaling is justified.

## Documentation

Use the [Documentation Index](README.md) to navigate the project guides and specifications. The [Flutter Client Guide](med_chat/README.md), [Django Backend Guide](backends/django_chat/README.md), [Healthcare Domain Guide](backends/django_chat/HEALTHCARE.md), and [Conversation Coordination and NLU Guide](backends/django_chat/CONVERSATION_COORDINATION.md) describe current implementation details.

### Modular prompt assembly (4 December 2026)

- Added `PromptBuilder` to load and combine nine Markdown prompt modules in a fixed order.
- Connected `GemmaResponder` to the modular prompt loader.
- Preserved dynamic date/time context, task context, and conversation-history ordering.
- Retained legacy single-string prompt support in `PromptBuilder` and kept `gemma_system_prompt.md` as a reference/fallback.
- Verified the integration with 26 passing chat tests and a clean `python manage.py check`.
- All modules are currently loaded for final AI responses; selective module loading and token reduction are not yet implemented.
- The AI intent-detection and availability-parameter extraction prompts remain separate from Prompt Builder.

The next prompt-related work is to review the assembled module content against the original monolithic prompt, correct any omissions or wording drift, and only then consider task-specific prompt selection. Prompt tuning is deliberately deferred while functionality continues to develop.
## 8 December 2026 — NLU classifier and device verification

The supervised scikit-learn classifier has a recorded five-class evaluation result of 50/50 (100.00%) on the current fixed evaluation set, using 293 training examples and 50 evaluation examples. The configured development threshold is 90%. This is a dataset-specific result, not a guarantee for unseen messages. The next step is to evaluate fresh utterances collected from realistic usage, inspect misclassifications, and expand coverage without training/evaluation leakage.

The runtime `Intent` enum was extended with `AI_REQUIRED` and `OUT_OF_CONTEXT` after tests exposed a missing-label mismatch. The AI-required path remains the fallback for messages not handled by deterministic NLU/domain logic. Keep the rule-based and ML classification responsibilities explicit, and verify that classifier labels map consistently to runtime intents.

A physical mobile-device chat test against the Django development server succeeded, and the user reported that response performance felt very good. Record this as qualitative verification only; do not treat it as a measured latency benchmark. Continue to keep Gemma/LiteRT-LM behind the Django backend rather than exposing the local inference server to the mobile device.

The development logging view was simplified: incoming questions are displayed in light cyan/blue, NLU replies in green, AI/Gemma replies in yellow, and errors in red. The concise reply line includes the response source and elapsed time. The verbose history-preparation and intermediate coordinator timing messages were removed from the preferred console output.


## 8 December 2026 — Local-first chat integration checkpoint

### Completed in this iteration

- Removed Demo Account chat handling from the active authenticated chat path.
- Kept Drift as the local persistence layer and UI-facing source of truth.
- Added `ChatCoordinator` implementing `ChatRepository` and composing `DriftChatRepository` with `RemoteChatRepository`.
- Wired `ChatPage` to the shared `ApiClient` and the coordinator; no second Dio client is created for chat.
- Implemented the first online exchange: local user-message insert, remote conversation creation/mapping, Django message POST, remote message GET, local synchronization metadata update, and local assistant-message insert.
- Confirmed `flutter analyze` reports no issues after the coordinator and ChatPage changes.
- Previously confirmed 17 ChatCubit tests passing.
- User confirmed that login and a basic message exchange returned a response from the Flutter app.

### Verification still in progress

Hard questions that should reach the AI/Gemma fallback are still being tested by the user. The basic exchange confirms the app-to-Django response path, but it does not by itself prove all AI-required prompts, long-running inference, or failure cases.

### Next priorities

1. Complete device tests for AI-required questions and verify that NLU-handled and AI-handled messages both display correctly.
2. Implement durable pending-operation synchronization and an automatic retry policy for transient failures.
3. Add explicit sync triggers and reconciliation for messages/conversations after reconnect or app restart.
4. Propagate conversation deletion to Django and define behavior for local pending-delete records.
5. Reconcile remote conversation metadata (including server session numbering) with local records.
6. Expand failure/recovery tests and retain the existing idempotency regression tests.
7. Revisit simultaneous first-submission concurrency on PostgreSQL; the SQLite test-environment case is deferred.

### Scope boundary

The current implementation includes a chat-specific durable synchronization service, not a general application synchronization engine. Pending messages and deletion tombstones are persisted in Drift and processed sequentially on chat initialization, connectivity restoration, app resume, and relevant chat operations. Per-message duplicate-safe replay uses a client-generated UUID persisted in Drift and enforced by Django. A continuously scheduled worker while the app is terminated, a general-purpose operation queue, and complete incremental remote-history reconciliation remain future work. Remote reconciliation matches USER messages by `client_message_id`, not message content.

The simultaneous first-submission concurrency test currently fails in the SQLite test environment with `database table is locked`. This is a known limitation and is deferred until PostgreSQL migration; do not claim that this concurrency scenario has passed.


## 9 December 2026 — Localized application welcome configuration

### Completed in this iteration

- Added the Django `apps.configuration` app with `AppSetting` and `LocalizedContent` models.
- Added the public read-only `GET /api/configuration/` endpoint with a language query parameter and a `seed_configuration` management command.
- Seeded Indonesian (`id`) and English (`en`) `welcome_message` content.
- Added Flutter `RemoteConfigurationDataSource` and connected it to the saved language preference.
- Passed the localized welcome text to `ChatCubit` and displayed it as a temporary assistant UI message for new/empty chats.
- Kept the welcome out of chat persistence and AI inference; existing conversations with messages are not modified.
- Made configuration retrieval failure non-fatal so the user can continue into chat without the welcome.
- `flutter analyze` completed with no issues after the Flutter changes.

### Remaining configuration work

- Load the chat immediately and retrieve configuration in the background rather than waiting for the bounded configuration request.
- Define configuration versioning, publication lifecycle, caching, and refresh behavior.
- Add server-driven theme/branding delivery and an appropriate administration workflow.
- Add focused automated tests for language selection, missing localized content, request failure, and welcome-message display rules.


## 12 December 2026 — Client-generated UUID and server-side idempotency

### Completed

- Added client-generated RFC 4122 UUID v4 generation for each new USER message.
- Persisted `client_message_id` in Drift before the remote request; retries retain the original key.
- Added nullable `client_message_id`, `processing_status`, and `processing_started_at` to the Django Message model.
- Added a conditional unique constraint on `(conversation, client_message_id)` for non-null client IDs.
- Implemented server handling for completed duplicates (HTTP 200), active processing duplicates (HTTP 202), payload conflicts (HTTP 409), and retries of FAILED or expired PROCESSING messages.
- Updated Flutter reconciliation to match the remote USER message by `client_message_id`; when a duplicate is still processing, the client polls the transcript rather than generating a new key.
- Verified sequential replay, payload conflict, failed-message retry, and duplicate-during-processing behavior.
- Verified the SQLite partial unique index exists with the intended `client_message_id IS NOT NULL` condition.

### Verification record and deferred concurrency

- The chat API module passed 20 tests before the simultaneous first-submission test was added.
- The duplicate-during-processing concurrency test passed using separate database connections.
- Manual API checks confirmed completed duplicate replay returns the original message and payload mismatch returns HTTP 409 without creating another record.
- The full Django suite previously passed 54 tests; Flutter analysis reported no issues and all 30 Flutter tests passed in that verification session.
- The simultaneous first-submission test using the same idempotency key currently fails in the SQLite test environment with `database table is locked`. It is not a passing test and is intentionally deferred.
- Do not change the current SQLite implementation solely to work around this test-environment limitation. Revisit PostgreSQL row locking, unique-constraint conflict handling, concurrent integration tests, and processing-lease/duplicate-AI-execution risks after migration.

### Remaining chat synchronization work

- Durable automatic retry scheduling and recovery after app/process termination.
- A continuously scheduled background worker while the app is terminated.
- Complete incremental remote-history reconciliation and a general-purpose operation queue for non-chat operations.
- PostgreSQL concurrency validation and processing-lease hardening.


## 12 December 2026 — Persistent message reply association

**Completed and verified:** Django migration `0007_message_reply_to` adds the nullable `Message.reply_to` foreign key; assistant creation assigns the originating USER message; `MessageSerializer` exposes the related UUID as read-only API output. Flutter `ChatMessage` and Drift schema v7 persist the resolved association, and `MessageList` uses it to group responses with their questions while retaining a fallback for legacy unlinked messages. The user verified online and offline-synchronized pairs, API UUID values, and persistence after a full app restart.

**Recorded validation:** 50 Flutter tests passed and `flutter analyze` reported no issues. Django migration checks reported no model drift, and 19 `MessageAPITests` passed. The simultaneous initial idempotency-key concurrency case remains deferred to PostgreSQL because SQLite reports `database table is locked`; it is not counted as passing.

See [Persistent Reply Association](CHAT_MESSAGE_REPLY_ASSOCIATION.md) and [Chat Message Idempotency](CHAT_MESSAGE_IDEMPOTENCY.md).

## Conversation context manager implementation (17 December 2026)

The backend `ConversationContextManager` is implemented for supported doctor-availability and pharmacy-hours tasks. It provides follow-up retention, explicit entity updates, task switching, reset detection, timestamps/expiration, and entity provenance. The initial implementation is deliberately limited and is not a general Action/Workflow engine. See [Conversation Context Manager](CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md).


## Facility discovery backlog (17 December 2026)

The next facility-listing behavior is deliberately distinct from doctor availability:

- `klinik yang tersedia di mana saja?` should list all registered clinics/hospitals, regardless of the previous doctor specialty or date context.
- `klinik untuk jantung di mana saja?` should list all facilities that support cardiology, without doctor names, schedules, or appointment dates.

These are expected behaviors, not implemented intents. Add separate facility-discovery intent(s) and a facility/service query rather than reusing the doctor schedule formatter.

### 7. Conversational GENUI and current regressions — 17 December 2026

Implemented in the current development slice:

- Booking intent displays a short conversational instruction and exactly one compact Booking button. Tapping it opens the same appointment dialog used by the toolbar calendar action.
- Booking completion is represented by a new appointment event card in the conversation. Chat history is append-only; a later cancellation event does not rewrite the original booking card.
- Cancellation intent can present active appointments as selectable cancellation options. The user can choose an appointment and proceed through the cancellation confirmation flow; a successful cancellation is represented by a separate event card.
- Status remains available through the Ongoing destination or a separate status request, rather than being shown as a second button beside the booking action.
- The standalone booking UI remains available.

Outstanding regressions:

1. **Chrome text rendering:** the app is visible again in Chrome, but some glyphs appear as empty squares and schedule digits/spacing look abnormal. Raw Django Markdown inspected during testing contains the correct characters. Investigate Flutter Markdown/text styles, font fallback, letter spacing, Unicode punctuation/list markers, and custom appointment card/timestamp rendering. Root cause is not confirmed.
2. **Informal Indonesian cancellation phrasing:** `saya mau batalkan` works, while `saya mau batalin booking` falls through to an unrelated doctor-selection response. Add informal Indonesian and mixed-language phrases and regression tests; cancellation must win over doctor-selection routing.

Preserve Chrome startup and the previously working Android booking flow while fixing both issues. These issues are not yet resolved and must not be reported as passing.


## 20 December 2026 — chat-first navigation and app-entry experience

The current Flutter client now uses Chat, Services, Status, and Notifications as its primary destinations. A conventional home dashboard is intentionally out of scope: Chat remains the post-authentication landing experience. The authenticated shell has a two-row header, with account identity and Settings on row one, and the active section title on row two. Chat places New Chat, History, and Copy Conversation alongside its title. Profile and Logout are in the account avatar menu.

The app-launch splash handles initial session restoration. A distinct short post-login transition is shown only after a successful interactive login, then routes directly to Chat. Returning authenticated users skip the post-login transition. Developer Settings are debug-only and now present backend URL presets, save/test actions, and build information in clearly separated mobile-friendly sections. Status displays Active/History appointment views and an active appointment count. The Notifications inbox exists, but unread badge counts remain dependent on a future notification API/data source.

**Next UI follow-ups:** connect unread notification counts when a notification source is implemented; continue validating the splash/login transitions on cold start, valid-session restore, expired-session restore, and successful login; verify the responsive two-row header on narrow devices. Do not add a home dashboard unless the product direction changes explicitly.
