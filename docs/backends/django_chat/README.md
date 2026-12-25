# Django Chat Backend

This directory contains MedChat's Django REST Framework backend. The service is a modular monolith with three current Django apps:

- `apps.accounts`: application Account, AuthIdentity, login, and JWT refresh.
- `apps.chat`: Conversation and Message models/APIs, rule-based NLU, conversation coordination, and AI responders.
- `apps.healthcare`: facilities, departments, doctors, specialties, schedules, appointments, doctor availability, and configuration-backed pharmacy hours.

**Last updated:** 17 December 2026

## Current Status

Implemented:

- Django project configuration in `config/`.
- Account and AuthIdentity identity models.
- Django built-in User authentication by email and password.
- Identity mapping from Django User to application Account.
- JWT login and refresh endpoints using SimpleJWT.
- Account-scoped Conversation and Message API operations.
- Conversation and Message UUID primary keys.
- Client-generated `client_message_id` with per-conversation conditional uniqueness and server-side idempotent message submission.
- USER message processing lifecycle with `PROCESSING`, `COMPLETED`, and `FAILED` states, plus a five-minute processing lease.
- Django Admin registration for account/chat data as configured in the service.
- Automated chat, account, and healthcare tests. The latest recorded full Django suite passed 54 tests before the deferred simultaneous-first-submission test was added; see [Chat Message Idempotency](../../CHAT_MESSAGE_IDEMPOTENCY.md) for the exact verification boundary.
- Flutter integration for login and the basic conversation/message API flow, manually verified from Flutter Web.
- Rule-based NLU engine and conversation coordinator run before the AI responder.
- Deterministic handling of recognized greetings, selected date/time phrases, doctor-availability requests, and pharmacy-hours requests.
- Doctor availability supports specific dates, Monday–Sunday calendar weeks, and full calendar months in Indonesian and English; month ranges handle year rollover and are searched date by date.
- `ConversationContextManager` retains supported doctor/pharmacy task context, merges explicit entity updates, detects resets, and expires timestamped context after its configured TTL.
- AI fallback through the `BaseResponder` abstraction for unhandled/open-ended requests.
- `GemmaResponder` integration with the local LiteRT-LM OpenAI-compatible endpoint.
- `SimpleResponder` as a fixed development/test provider.

Not yet implemented or incomplete:

- A provider-neutral structured AI response contract (the current responder returns plain text).
- Action registry/execution and workflow orchestration.
- Registration and password-reset flows in the Flutter client.
- Client-side automatic token refresh/retry and expired-session recovery.
- Clear-all conversation history is not implemented. The Flutter conversation-history sheet supports listing, selecting, creating, and deleting individual sessions.
- Full automated end-to-end Flutter/Django tests.
- Production deployment hardening.

The local development setup intentionally retains SQLite and `DEBUG=True`. Do not expose this development service publicly or use it with real patient data.

For the complete client/server key contract, response behavior, SQLite limitation, and PostgreSQL follow-up, see the repository's [Chat Message Idempotency guide](../../CHAT_MESSAGE_IDEMPOTENCY.md).

## Project Structure

```text
backends/django_chat/
├── config/                 # Django project settings and root URLs
├── apps/
│   ├── accounts/           # Account, AuthIdentity, authentication API
│   ├── chat/               # Conversation and Message API
│   │   ├── nlu/            # Intent models, rules, entity extraction, NLU engine
│   │   └── coordination/   # ConversationCoordinator and deterministic/AI routing
│   └── healthcare/         # Facilities, doctors, specialties, schedules, appointments, pharmacy-hours service
├── requirements/           # Python dependency files
├── .env                    # Local secrets; ignored by Git
├── .env.example            # Safe template for local setup
└── manage.py
```

The local virtual environment and database files are development state and should not be committed.

## Development Setup

Open Windows CMD in `backends/django_chat/`, activate the backend virtual environment, and ensure dependencies are installed from the service's requirement files. Copy `.env.example` to `.env` and replace the placeholder with a private random Django secret key before starting the backend. Do not commit or share `.env`.

Start the Django development server with:

```cmd
py manage.py runserver 0.0.0.0:8000
```

Using `0.0.0.0` allows host and Android Emulator access. Flutter Web currently calls Django at `http://127.0.0.1:8000`.

Apply migrations when required:

```cmd
py manage.py migrate
```

Run Django system checks:

```cmd
py manage.py check
```

Run the chat API/security test package:

```cmd
py manage.py test apps.chat.tests
```

The explicit `apps.chat.tests` target is the verified command. A broader `python manage.py test apps.chat` invocation previously encountered a test discovery import issue; use the explicit package target unless discovery is deliberately repaired and retested.

## Development Environment

Current development configuration includes:

- Django `DEBUG=True`.
- SQLite.
- `SECRET_KEY` loaded from `.env`.
- `.env` ignored by Git.
- Local CORS configured permissively for Flutter Web development.
- `ALLOWED_HOSTS` entries for the local development hostnames/IPs used by the client.

For local Flutter Web, the Flutter development server may select a different origin port between runs. `CORS_ALLOW_ALL_ORIGINS=True` is currently a development convenience, not a production recommendation. The Android app also has a development cleartext-HTTP allowance for local testing. Production must use HTTPS and restrictive CORS/host settings.

## Identity and Authentication

### Account and AuthIdentity

`Account` represents the MedChat application identity and has a UUID primary key, `created_at`, and `updated_at`.

`AuthIdentity` links an Account to an external identity provider:

- `account`: foreign key to `Account`.
- `provider`: provider name.
- `provider_user_id`: identifier within the provider.
- Unique constraint on `(provider, provider_user_id)`.

The current provider name for Django credentials is `django`.

### Django User

The built-in Django User model stores username, email, password hash, and active status. The Account model does not store email/password credentials.

`LoginSerializer`:

1. Validates the request email and password fields.
2. Finds Django User records with `email__iexact`.
3. Requires exactly one matching user.
4. Authenticates with Django's `authenticate()` function.
5. Rejects invalid credentials and inactive users.

`get_account_for_django_user(user)` retrieves the associated `AuthIdentity`. If none exists, it creates an Account and an AuthIdentity within a transaction. The mapping is created on the first successful login.

### Login endpoint

```http
POST /api/auth/login/
Content-Type: application/json
```

Request:

```json
{
  "email": "user@example.com",
  "password": "<password>"
}
```

Successful response:

```json
{
  "access": "<access-token>",
  "refresh": "<refresh-token>",
  "account": {
    "id": "<account-uuid>"
  }
}
```

The access token includes the application `account_id` claim. The client sends the access token in the `Authorization: Bearer <token>` header for protected chat APIs.

There is no public registration endpoint in the current API. Create development users through Django Admin or a controlled Django shell workflow. Ensure each email has exactly one Django User record: the login serializer intentionally rejects duplicate email matches.

### Refresh endpoint

```http
POST /api/auth/refresh/
Content-Type: application/json
```

Request:

```json
{
  "refresh": "<refresh-token>"
}
```

The endpoint validates the refresh token and verifies that the referenced Account exists. It returns a new `access` token. Flutter currently stores the refresh token but does not yet automatically call this endpoint when an access token expires.

## AI Responder Configuration

The backend selects a responder using `AI_PROVIDER`:

| Setting | Behavior |
|---|---|
| `AI_PROVIDER=gemma` | Uses `GemmaResponder` and the LiteRT-LM OpenAI-compatible endpoint. This is the default in the current Django settings. |
| `AI_PROVIDER=simple` | Uses `SimpleResponder`, which returns a fixed development/test response. |

Gemma connection settings are read from `GEMMA_API_URL`, `GEMMA_MODEL`, and `GEMMA_TIMEOUT`. The legacy `GEMMA_SYSTEM_PROMPT` setting remains available for compatibility/reference, but the active `GemmaResponder` now initializes `PromptBuilder()` to load the modular prompt files. Defaults are defined in `config/settings.py`. The responder interface returns assistant text. `ConversationCoordinator` runs `NLUEngine` before creating a responder. Supported deterministic requests are handled without AI; unrecognized requests fall back through the configured responder factory. Doctor-availability requests recognized by the current rules use extracted entities and the Django availability service. General structured AI output, action selection, and workflow coordination remain future work.

## AI Response Evaluation

The development-only runner `apps/chat/tests/test_ai_responses.py` evaluates named conversation cases through `ConversationCoordinator`. The corresponding prompt/history cases remain in `ai_test_cases.json` beside the runner. This runner is an integration/evaluation tool, separate from the ordinary Django unit/API test suite: it uses Python's `unittest.TestCase` and the configured application database so that the Healthcare availability service can query seeded development data. Verify the active database and run `seed_healthcare` before evaluating cases that depend on availability records.

The runner does not call `get_responder()` for every case. It injects a tracking responder factory into the coordinator and records the actual path:

- **NLU** (green): the coordinator returned without invoking the AI responder factory.
- **AI** (yellow): the coordinator invoked the configured responder.

The source label appears immediately before each response and in the final performance summary. The runner also displays hardware information, optional validations, per-case total time, actual AI inference time, provider-reported token usage, and a compact summary table. Unavailable values are shown as `--`. Selected-case execution and the live selected-test counter remain supported.

The compact summary uses `TOTAL(s)`, `AI(s)`, `IN/OUT`, `TOKENS`, and `TOK/s`. `AI(s)` measures time inside the responder call, not the entire coordinator path. `TOK/s` is total provider-reported tokens (input plus output) divided by AI inference duration. It is an application-level metric and must not be compared directly with LiteRT-LM decode-only speed.

The 3 December 2026 evaluation recorded 11 successful cases: 5 NLU-routed and 6 AI-routed. Aggregate AI inference was 345.94 seconds. The earlier 9-AI-case baseline was 608.25 seconds, so the observed aggregate inference reduction was 262.31 seconds (approximately 43.1%). The run is a point-in-time evaluation, not a repeated controlled benchmark. It measures both the route distribution and the model work required by the test prompts.

An `OK` result without a specific validator means that the response was non-empty; it does not guarantee semantic correctness. In particular, the NLU source label proves only that the responder was not invoked. It does not prove an availability query returned the intended catalogue or schedule. See [Conversation Coordination and NLU](CONVERSATION_COORDINATION.md) for test-case routes and known rule coverage gaps.

Token counts come from provider usage metadata, not estimates. NLU cases naturally have no AI token usage. `--` is used for unavailable metrics rather than `N/A`. Keep application-level measurements distinct from raw LiteRT-LM benchmark results; see the [Local LLM Performance Baseline](../../performance/medchat_local_llm_performance_baseline.md).

## Data Models

### Conversation

| Field        | Type / behavior                                                                      |
| ------------ | ------------------------------------------------------------------------------------ |
| `id`         | UUID primary key, generated automatically                                            |
| `account`    | Foreign key to Account; assigned by backend ownership logic and read-only to clients |
| `title`      | Conversation title                                                                   |
| `created_at` | Automatically set on creation                                                        |
| `updated_at` | Automatically updated                                                                |

### Message

| Field          | Type / behavior                                                        |
| -------------- | ---------------------------------------------------------------------- |
| `id`           | UUID primary key, generated automatically                              |
| `conversation` | Foreign key to Conversation; cascade deletion; reverse name `messages` |
| `role`         | `USER`, `ASSISTANT`, or `SYSTEM`                                       |
| `content`      | Message text                                                           |
| `payload`      | Nullable JSON field for structured content                             |
| `client_message_id` | Nullable client-generated UUID; unique per conversation when present |
| `processing_status` | `PROCESSING`, `COMPLETED`, or `FAILED`; historical messages default to `COMPLETED` |
| `processing_started_at` | Timestamp used to evaluate the five-minute processing lease |
| `created_at`   | Automatically set on creation                                          |

The roles identify the message speaker/type. The message creation endpoint accepts only `USER` messages from the client. After saving a user message, the backend builds recent USER/ASSISTANT conversation history and calls the responder selected by `AI_PROVIDER`. The default setting is `gemma`, which uses `GemmaResponder` and the configured LiteRT-LM endpoint; setting `AI_PROVIDER=simple` selects the fixed `SimpleResponder` response for development/testing. The returned assistant text is stored as an `ASSISTANT` message. `SYSTEM` remains reserved for backend/AI instructions and context, and is filtered from the normal Flutter chat UI. This is basic text generation, not yet structured intent/action/workflow orchestration.


### Conversation sessions

Account conversations have a sequential `session_number` assigned by the backend. The sequence is maintained per Account and is not reused when a conversation is deleted. Allocation is performed transactionally to avoid assigning the same number to concurrent conversation creations. The `session_number` is exposed as read-only API data.

A conversation title is generated from the first USER message when the conversation still has its initial title. Later messages do not continually replace the title. Flutter uses the session number, title, and conversation timestamps in its conversation-history UI.

## API Endpoints

All routes are mounted under `/api/`.

| Method    | Endpoint                                         | Description                                                    |
| --------- | ------------------------------------------------ | -------------------------------------------------------------- |
| POST      | `/api/auth/login/`                               | Authenticate a Django User and return tokens plus Account UUID |
| POST      | `/api/auth/refresh/`                             | Validate refresh token and return a new access token           |
| GET       | `/api/conversations/`                            | List conversations belonging to the authenticated Account      |
| POST      | `/api/conversations/`                            | Create a conversation for the authenticated Account            |
| GET       | `/api/conversations/{conversation_id}/`          | Retrieve an owned conversation                                 |
| PUT       | `/api/conversations/{conversation_id}/`          | Fully update an owned conversation                             |
| PATCH     | `/api/conversations/{conversation_id}/`          | Partially update an owned conversation                         |
| DELETE    | `/api/conversations/{conversation_id}/`          | Delete an owned conversation                                   |
| GET       | `/api/conversations/{conversation_id}/messages/` | List messages in an owned conversation                         |
| POST      | `/api/conversations/{conversation_id}/messages/` | Create a message in an owned conversation                      |
| GET       | `/api/messages/{message_id}/`                    | Retrieve a message owned through its conversation              |
| PUT/PATCH | `/api/messages/{message_id}/`                    | Update an owned message                                        |
| DELETE    | `/api/messages/{message_id}/`                    | Delete an owned message                                        |

### Create a message

```http
POST /api/conversations/{conversation_id}/messages/
Authorization: Bearer <access-token>
Content-Type: application/json
```

Example request body:

```json
{
  "role": "USER",
  "content": "I have a headache.",
  "client_message_id": "a1c4d9e2-7f83-4c6b-9a10-123456789abc",
  "payload": null
}
```

The parent conversation is taken from the URL and assigned by the view. The client does not send a writable `conversation` field in the JSON body. Flutter supplies `client_message_id`; it is optional for backward compatibility with older clients, but current Flutter submissions include it and reuse the same UUID for retries. The key is immutable after message creation and is unique within its conversation.

### Assistant response generation

Submit a `USER` message through `POST /api/conversations/{conversation_id}/messages/`. The backend stores the user message, assembles recent conversation history, runs `ConversationCoordinator` (NLU first, AI fallback), and stores the returned text as an `ASSISTANT` message. The API response body remains the USER message; retrieve the message list to see both records.

Idempotency responses for a request with `client_message_id` are:

- `201 Created`: a new USER message was created and processed.
- `200 OK`: the same key and payload already completed; the existing USER message is returned without running NLU/AI again.
- `202 Accepted`: the same key and payload is already being processed; the response includes the existing message and `PROCESSING` status.
- `409 Conflict`: the key was previously used with a different role, content, or payload.
- `503 Service Unavailable`: AI provider processing failed; the USER message remains stored with `FAILED` status and can be retried using the same key.

A FAILED message or a PROCESSING message whose five-minute lease has expired can be claimed for retry with the same UUID. The lease currently has no heartbeat/renewal mechanism; if a request runs longer than the lease, duplicate AI execution remains a risk to revisit during concurrency hardening.

If responder generation fails, the API returns an AI service error (the current view implementation maps normalized AI-provider failures to HTTP 503). The USER message has already been saved and remains in the conversation; clients must not assume the failed request rolled it back. Flutter reloads the conversation to reconcile the persisted message and displays a transient error associated with that message and conversation. The error panel is client presentation state and is not stored as a Message record. Clients cannot create `ASSISTANT` or `SYSTEM` messages through this endpoint, nor change a user message role to impersonate the assistant. Non-user messages are backend-owned and cannot be edited by clients.

## Authorization Model

The authenticated JWT contains the application `account_id`. Conversation querysets are scoped to that Account. Message collection and detail operations are scoped through the parent conversation's Account. The client does not send an Account ID as proof of ownership.

The chat test package covers account ownership, message creation, responder behavior, and client role restrictions. Consult the latest local test run rather than treating historical test counts in this guide as a current verification result. Rerun the suite with `py manage.py test apps.chat.tests` after backend changes.

## Flutter Integration Notes

Flutter Web uses the development base URL `http://127.0.0.1:8000`. Android Emulator uses `http://10.0.2.2:8000`; emulator verification remains outstanding. Start the server with `0.0.0.0:8000` when host/emulator connectivity is needed.

The client uses Dio and attaches the access token to protected requests. The current manual integration verification showed:

- `GET /api/conversations/` → `200`.
- `GET /api/conversations/{uuid}/messages/` → `200`.
- `POST /api/conversations/{uuid}/messages/` → `201`.
- A subsequent message GET returned the updated list.

The above were manual requests observed in the Django development-server log, not automated end-to-end tests.

## Security and Production Limitations

Authentication and account ownership enforcement are implemented, but the current service remains development-only:

- `DEBUG=True` and SQLite are retained intentionally.
- Local CORS is permissive to support the changing Flutter Web dev-server port.
- Local development uses HTTP.
- Production secret management, database deployment, TLS, restrictive CORS, rate limiting, logging/monitoring, backup/restore, and privacy/compliance review remain deferred.

Do not expose the current development service publicly or use real patient data before production security, privacy, clinical safety, and applicable regulatory requirements have been reviewed.

## Verification Record

- `python manage.py check`: no issues reported in the 3 December 2026 session.
- `python manage.py test apps.chat`: 26 tests passed in the 3 December 2026 session.
- The NLU/AI evaluation runner: 11/11 cases successful; 5 NLU and 6 AI routes; 345.94 seconds total AI inference in the recorded run.
- An earlier full Django suite run passed 35 tests; the 3 December run targeted `apps.chat`, not the full project suite.
- Manual account login from Flutter Web succeeded on 26 November 2026.
- Manual authenticated conversation/message requests succeeded, including user-message creation (`201 Created`).
- `apps/chat/responders.py` provides `BaseResponder`, `SimpleResponder`, `GemmaResponder`, and `get_responder()`.
- `config/settings.py` defaults `AI_PROVIDER` to `gemma`; provider and Gemma endpoint/model/timeout/system-prompt settings are environment-configurable.
- `MessageListCreateView` saves the USER message, calls `ConversationCoordinator`, and then saves the ASSISTANT response. The coordinator only invokes the responder on its AI fallback path. Processing is not wrapped in a transaction that rolls back the already-saved USER message on AI-provider failure.
- API tests cover account scoping, message creation, responder behavior, and client role restrictions.

## Related Documentation

- [Repository README](../../../README.md)
- [Project Overview](../../PROJECT_OVERVIEW.md)
- [Application Architecture](../../ARCHITECTURE.md)
- [Backend Architecture](../ARCHITECTURE.md)
- [Conversation Coordination and NLU](CONVERSATION_COORDINATION.md)
- [Development Roadmap](../../DEVELOPMENT_ROADMAP.md)


## Healthcare domain and availability

The `apps.healthcare` app implements facility, department, doctor, doctor-assignment, MedicalSpecialty, DoctorSchedule, and Appointment models. Pharmacy opening hours are a separate configuration-backed MVP using `AppSetting` key `pharmacy_directory`; see [Pharmacy Data Setup](PHARMACY_DATA_SETUP.md). DoctorAssignment references a normalized MedicalSpecialty record. The `seed_healthcare` command creates 3 demo facilities, 11 departments, and 10 doctors with schedules covering 1 November–31 December 2026.

The availability service queries doctors by specialty/date and optional facility and accounts for confirmed appointments. For requests matching the current NLU rules, `ConversationCoordinator` extracts parameters and calls the service directly. Unmatched wording may still fall back to Gemma. Django remains authoritative for schedule data. The first booking APIs now provide specialty/doctor discovery, fixed-duration availability, appointment creation/listing, and cancellation. The booking service checks interval overlap across all assignments for the same doctor and locks the doctor record during creation; PostgreSQL concurrency behavior still needs verification because SQLite does not provide equivalent row-lock semantics.

See the [Healthcare Domain Guide](HEALTHCARE.md) for model relationships, availability behavior, limitations, and verification.

## Dynamic date and calendar context

`GEMMA_CONTEXT_TIME_ZONE` is configured as `Asia/Jakarta`. `build_datetime_context()` calculates the current local date/time and Monday–Sunday ranges for this week and next week on each AI request. The NLU coordinator now handles a subset of date/time questions deterministically, but the current evaluation phrase requesting today's date still routed to AI. Relative date ranges such as `minggu depan` need more complete extraction. A question that falls through to Gemma may still receive an incorrect calendar answer.

## Latest verification snapshot

The latest recorded commands completed as follows:

```cmd
python manage.py check
python manage.py seed_healthcare
python manage.py test apps.healthcare
python manage.py test
```

- System check: no issues.
- Seed: 3 facilities, 11 departments, 10 doctors.
- Healthcare tests: 10 passed.
- Full Django suite: 35 passed.

Rerun these commands against the exact checkout before submission. The project remains development-only (`DEBUG=True`, SQLite, permissive local CORS) and must not be used with real patient data or exposed publicly without production hardening.

## Modular system prompt and Prompt Builder

The active `GemmaResponder` initializes `PromptBuilder()` without passing `GEMMA_SYSTEM_PROMPT`. The builder loads nine required Markdown modules from `config/prompts/`, in a fixed order, and assembles them into one core system instruction. Missing directories, missing files, and empty modules raise explicit errors during initialization rather than silently producing an incomplete prompt.

The modules are:

1. `core.md`
2. `scope.md`
3. `clarification.md`
4. `language_style.md`
5. `identity.md`
6. `calendar.md`
7. `safety.md`
8. `priorities.md`
9. `principles.md`

For final response generation, `build_messages()` places the assembled core prompt first, followed by optional dynamic date/time context, optional task context (such as verified healthcare availability results), and then the conversation history. The existing legacy `core_prompt` option remains supported by the builder, but the active responder now uses modular loading.

Prompt Builder is not a replacement for NLU or the responder. It is the prompt-assembly component used when the AI response path is selected. Deterministic NLU responses can bypass it. The separate AI intent-detection and availability-parameter extraction requests still use their dedicated prompts and are not yet routed through the builder.

All nine modules are currently included for each final AI response. This is a maintainability and prompt-organization improvement, not yet selective prompt loading or token reduction. The original `config/gemma_system_prompt.md` remains in the repository as a reference/fallback pending a content-equivalence review.

### 4 December 2026 verification

After connecting the modular prompt to `GemmaResponder`, the developer ran the chat test suite: 26 tests passed. `python manage.py check` reported no issues. The test results verify the exercised test cases and Django configuration; they do not prove that every original prompt instruction is semantically preserved. See the [Conversation Coordination and NLU guide](CONVERSATION_COORDINATION.md) for the runtime flow and the [Local LLM Performance Baseline](../../performance/medchat_local_llm_performance_baseline.md) for the latest measurements.
## 8 December 2026 development update

### NLU classifier status

The current supervised classifier uses five labels: `GREETING`, `DATE_TIME`, `FIND_AVAILABLE_DOCTORS`, `AI_REQUIRED`, and `OUT_OF_CONTEXT`. The runtime `Intent` enum was extended with `AI_REQUIRED` and `OUT_OF_CONTEXT` after a label mismatch surfaced in response tests. The latest recorded training run used 293 training examples and 50 evaluation examples, achieving 50/50 (100.00%) on that fixed evaluation set against a 90% development threshold. This result must not be treated as guaranteed accuracy on unseen user messages. See the [ML NLU guide](nlu/ml/README.md).

### Physical-device verification

The Flutter client successfully exchanged chat messages from a physical mobile phone with the Django development backend. The user reported very responsive behavior after the NLU improvements. This is qualitative verification rather than a measured latency benchmark. In the local development arrangement, the phone connects to Django over the local network while the LiteRT-LM/Gemma inference service stays on the development machine behind the backend.

### Development logging

The preferred chat console output displays incoming questions in light cyan/blue, NLU reply labels in green, AI/Gemma reply labels in yellow, and errors in red. Reply timing includes the selected source (`[NLU]` or `[AI]`). The old request-received message is replaced by the question line, while verbose history-preparation and intermediate coordinator timing messages are removed from the preferred display. Avoid capturing credentials, tokens, or unnecessary patient information in logs.


## 8 December 2026 — Flutter local-first client integration

The Flutter client now uses a `ChatCoordinator` that composes local Drift persistence with this Django chat API. The client saves a user message locally, creates/maps a remote conversation when required, posts the USER message to the existing conversation message endpoint, then fetches the conversation messages to obtain the assistant response generated by the existing backend coordinator. The assistant message is subsequently stored in Drift.

No new inference endpoint was introduced. The existing `MessageListCreateView` / message creation flow remains responsible for persisting the USER message, running NLU-first routing, invoking the configured AI responder when required, and persisting the ASSISTANT response. The Flutter app continues to communicate with Django only; it does not access the local LiteRT-LM server directly.

The user confirmed that authenticated login and a basic message exchange worked from Flutter. Client-generated message UUIDs and server-side per-conversation idempotency are implemented. Manual retry reuses the original key; durable automatic retry, remote delete propagation, and full synchronization remain outside the completed scope. Simultaneous first-time submissions remain a known SQLite concurrency limitation deferred until PostgreSQL validation.


## 9 December 2026 — Application configuration API

A new `apps.configuration` Django app provides the first backend-managed application configuration capability. It contains:

- `AppSetting` for global key/value application settings.
- `LocalizedContent` for language-specific text identified by a key and language code.
- Serializers and a public read-only API view.
- A `seed_configuration` management command for initial settings and localized content.

The endpoint is `GET /api/configuration/`. Pass `language=id` or `language=en` to retrieve localized content for that language. The response includes a `language` value, a `settings` collection, and a `content` collection. The initial localized entry is `welcome_message`. The Flutter client uses this content for its post-login chat welcome experience. The endpoint is read-only and public; do not store secrets in `AppSetting` or `LocalizedContent`.

This endpoint does not yet provide a full configuration lifecycle: draft/published states, versioning, caching policy, theme/branding assets, and an administration workflow beyond Django admin are not part of the current scope.


## Persistent USER-to-ASSISTANT reply association (12 December 2026)

The `Message` model includes a nullable self-referencing `reply_to` foreign key. When `MessageListCreateView` creates the ASSISTANT response for a USER submission, it assigns `reply_to=user_message`. `MessageSerializer` exposes the related USER message UUID as a read-only `reply_to` field; clients cannot choose or forge this relationship. The schema change is migration `0007_message_reply_to`. USER messages have `reply_to: null`; newly generated ASSISTANT messages reference the USER message they answer. Historical messages may remain null.

Verification: `python manage.py migrate` applied `chat.0007_message_reply_to`; `python manage.py makemigrations --check --dry-run` reported no model drift; and `python manage.py test apps.chat.tests.test_message_api.MessageAPITests` passed 19 tests. The broader simultaneous-first-submission scenario remains deferred because of the known SQLite `database table is locked` limitation. See [Persistent Reply Association](../../CHAT_MESSAGE_REPLY_ASSOCIATION.md).

## Doctor schedule date-range verification (17 December 2026)

The developer ran the following focused regression command successfully: 46 tests passed across schedule presentation, doctor-availability phrasing, next-available coordination, and NLU/entity extraction.

```bash
python manage.py test apps.chat.tests.test_doctor_schedule_presentation apps.chat.tests.test_doctor_availability_phrasing apps.chat.tests.test_coordinator_next_available apps.chat.tests.test_nlu_engine
```

This is not a full Django-suite result. The test coverage includes `bulan ini`, `bulan depan`, English `this/next month`, year rollover, full-month date scanning, and an explicit month range overriding a previously stored week range. The healthcare demo schedule fixture still ends on 31 December 2026, so later months require additional schedule data.

## Web Admin API

The backend exposes a centralized `web_admin_api` Django app for the React web Admin. The API is mounted under `/api/admin/` and provides staff username/password login, session identity, metadata, permission-checked model CRUD endpoints, and custom-form submission. The API is deliberately frontend-independent; React is the current client, while Django remains responsible for authorization, validation, business logic, and persistence.

See [Web Admin API](../../../backends/django_chat/web_admin_api/README.md) and [Web Admin Architecture](../../../docs/WEB_ADMIN_ARCHITECTURE.md).
