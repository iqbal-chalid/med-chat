# Django Chat Backend

This directory contains MedChat's Django REST Framework backend. The service is a modular monolith with three current Django apps:

- `apps.accounts`: application Account, AuthIdentity, login, and JWT refresh.
- `apps.chat`: Conversation and Message models, APIs, and AI responders.
- `apps.healthcare`: facilities, departments, doctors, specialties, schedules, appointments, and availability services.

**Last updated:** 2 December 2026

## Current Status

Implemented:

- Django project configuration in `config/`.
- Account and AuthIdentity identity models.
- Django built-in User authentication by email and password.
- Identity mapping from Django User to application Account.
- JWT login and refresh endpoints using SimpleJWT.
- Account-scoped Conversation and Message API operations.
- Conversation and Message UUID primary keys.
- Django Admin registration for account/chat data as configured in the service.
- Automated chat, account, and healthcare tests; the latest recorded complete Django suite passed 35 tests.
- Flutter integration for login and the basic conversation/message API flow, manually verified from Flutter Web.
- Basic assistant text generation through the `BaseResponder` abstraction.
- `GemmaResponder` integration with the local LiteRT-LM OpenAI-compatible endpoint.
- `SimpleResponder` as a fixed development/test provider.

Not yet implemented or incomplete:

- A provider-neutral structured AI response contract (the current responder returns plain text).
- Action registry/execution and workflow orchestration.
- Registration and password-reset flows in the Flutter client.
- Client-side automatic token refresh/retry and expired-session recovery.
- Full conversation history/switch/delete/clear-all UI in Flutter.
- Full automated end-to-end Flutter/Django tests.
- Production deployment hardening.

The local development setup intentionally retains SQLite and `DEBUG=True`. Do not expose this development service publicly or use it with real patient data.

## Project Structure

```text
backends/django_chat/
├── config/                 # Django project settings and root URLs
├── apps/
│   ├── accounts/           # Account, AuthIdentity, authentication API
│   └── chat/               # Conversation and Message API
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

Gemma settings are read from `GEMMA_API_URL`, `GEMMA_MODEL`, `GEMMA_TIMEOUT`, and `GEMMA_SYSTEM_PROMPT`. Defaults are defined in `config/settings.py`. The current responder interface returns assistant text. Doctor-availability requests additionally use structured intent extraction and a Django availability service; general structured AI output, action selection, and workflow coordination remain future work.

## AI Response Evaluation

A development-only integration/evaluation runner named `test_ai_responses.py` exercises the configured AI responder with named conversation cases. The cases are maintained in `ai_test_cases.json` alongside the runner. This is separate from the ordinary Django unit/API test suite: it is intended to exercise the real responder and the Healthcare availability service against the configured application database, including the data populated by `seed_healthcare`.

The runner uses Python's `unittest.TestCase`, not Django's `SimpleTestCase` or Django `TestCase`. This avoids `SimpleTestCase`'s database-query prohibition and avoids Django `TestCase` transaction wrapping for this integration test. Its ORM queries use the database configured by the active Django settings, so the injected development data must exist in that database. The test class declares `databases = set()` to indicate that it does not request Django-managed test-database aliases. Do not confuse this runner with the isolated automated tests documented above; verify the active database configuration before running it.

The runner also supports selecting one case or starting from a specified case. Its live progress display shows the current position within the selected subset, for example `(2 of 4)`, while the case heading and final report retain the original case number. This makes partial evaluations easier to follow without renumbering the source cases.

The runner preserves the conversation messages in each case and can apply optional validations:

- `current_date`: checks that the response contains today's date in `YYYY-MM-DD` format.
- `contains_any`: checks that the response contains at least one configured keyword.

The evaluation output includes a hardware report (CPU, logical core count, installed memory, detected GPU, and OS), followed by each generated response and its validation result. A final performance table provides one row per test case with total duration, inference duration, input tokens, output tokens, total tokens, and output tokens per second. It also reports average and aggregate values.

Token metrics are read from provider usage metadata exposed by the responder. They are not inferred from response length. If the provider does not return usage metadata, token fields are shown as `N/A`. For a response that invokes the model more than once, such as availability intent extraction followed by response generation, the responder must accumulate usage from all calls and reset the counters for each top-level generation.

`TOKENS/s` in this runner means output tokens divided by the complete measured inference duration. It is an application-level average and should not be compared directly with LiteRT-LM's decode-only benchmark speed. Use the [Local LLM Performance Baseline](../../performance/medchat_local_llm_performance_baseline.md) for raw model benchmark results and comparison guidance.

For hardware comparisons, keep the model, prompt/test cases, system prompt, inference settings, and warm/cold-start conditions as consistent as possible. Treat each run as a measurement record; hardware details alone do not make runs directly comparable if the model or runtime configuration differs.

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
  "payload": null
}
```

The parent conversation is taken from the URL and assigned by the view. The client does not send a writable `conversation` field in the JSON body.

### Assistant response generation

Submit a `USER` message through `POST /api/conversations/{conversation_id}/messages/`. The backend stores the user message, assembles recent conversation history, invokes the configured responder, and stores the generated text as an `ASSISTANT` message. The API response body remains the created user message; retrieve the message list to see both records.

If responder generation fails, the API returns an AI service error (the current implementation returns HTTP 502 for the normalized AI-provider failure). The USER message has already been saved and remains in the conversation; clients must not assume the failed request rolled it back. Flutter reloads the conversation to reconcile the persisted message and displays a transient error associated with that message and conversation. The error panel is client presentation state and is not stored as a Message record. Clients cannot create `ASSISTANT` or `SYSTEM` messages through this endpoint, nor change a user message role to impersonate the assistant. Non-user messages are backend-owned and cannot be edited by clients.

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

- Backend system checks previously completed without issues.
- The `apps.chat.tests` package covers conversation and message API behavior. Test counts and pass status should be taken from the latest local test run.
- Manual account login from Flutter Web succeeded on 26 November 2026.
- Manual authenticated conversation/message requests succeeded, including user-message creation (`201 Created`).
- `apps/chat/responders.py` provides `BaseResponder`, `SimpleResponder`, `GemmaResponder`, and `get_responder()`.
- `config/settings.py` defaults `AI_PROVIDER` to `gemma`; provider and Gemma endpoint/model/timeout/system-prompt settings are environment-configurable.
- `MessageListCreateView` saves the USER message, calls the configured responder, and then saves the ASSISTANT response. The responder call is not wrapped in a transaction that rolls back the already-saved USER message on provider failure.
- API tests cover account scoping, message creation, responder behavior, and client role restrictions.

## Related Documentation

- [Repository README](../../../README.md)
- [Project Overview](../../PROJECT_OVERVIEW.md)
- [Application Architecture](../../ARCHITECTURE.md)
- [Backend Architecture](../ARCHITECTURE.md)
- [Development Roadmap](../../DEVELOPMENT_ROADMAP.md)


## Healthcare domain and availability

The `apps.healthcare` app implements facility, department, doctor, doctor-assignment, MedicalSpecialty, DoctorSchedule, and Appointment models. DoctorAssignment references a normalized MedicalSpecialty record. The `seed_healthcare` command creates 3 demo facilities, 11 departments, and 10 doctors with schedules covering 1 November–31 December 2026.

The availability service queries doctors by specialty/date and optional facility and accounts for confirmed appointments. Gemma extracts request parameters and phrases the verified result; Django remains authoritative for schedule data. The Appointment model and admin exist, but public booking/list/cancellation APIs and robust overlap/concurrency safeguards are not complete.

See the [Healthcare Domain Guide](HEALTHCARE.md) for model relationships, availability behavior, limitations, and verification.

## Dynamic date and calendar context

`GEMMA_CONTEXT_TIME_ZONE` is configured as `Asia/Jakarta`. `build_datetime_context()` calculates the current local date/time and Monday–Sunday ranges for this week and next week on each request. The Django shell output was verified for 1 December 2026. However, a mobile test still showed Gemma returning an incorrect next-week date despite receiving the correct context. This is a known unresolved model-following limitation; deterministic calendar-question handling in Django remains a recommended next step.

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
