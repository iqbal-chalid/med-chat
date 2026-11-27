# Django Chat Backend

This directory contains MedChat's Django REST Framework backend. The service is a modular monolith with two current Django apps:

- `apps.accounts`: application Account, AuthIdentity, login, and JWT refresh.
- `apps.chat`: Conversation and Message models and APIs.

**Last updated:** 26 November 2026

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
- Automated chat API/security tests.
- Flutter integration for login and the basic conversation/message API flow, manually verified from Flutter Web.

Not yet implemented or incomplete:

- AI response generation and AI provider integration.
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

The roles identify the message speaker/type. The message creation endpoint accepts only `USER` messages from the client. After saving a user message, the backend calls `SimpleResponder` and saves its fixed acknowledgement as an `ASSISTANT` message in the same transaction. `SYSTEM` remains reserved for backend/AI instructions and context, and is filtered from the normal Flutter chat UI. The current responder is not AI and does not interpret message content.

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

### Automatic assistant response (Phase 1)

For Phase 1, submit a `USER` message through `POST /api/conversations/{conversation_id}/messages/`. The backend stores the user message and a fixed assistant acknowledgement. The API response body remains the created user message; retrieve the message list to see both records. Clients cannot create `ASSISTANT` or `SYSTEM` messages through this endpoint, nor change a user message role to impersonate the assistant. Non-user messages are backend-owned and cannot be edited by clients.

## Authorization Model

The authenticated JWT contains the application `account_id`. Conversation querysets are scoped to that Account. Message collection and detail operations are scoped through the parent conversation's Account. The client does not send an Account ID as proof of ownership.

The backend security test package previously passed 13 tests, including account ownership scenarios. Phase 1 adds API tests for automatic response creation, client role restrictions, and prevention of client-side role changes; rerun the suite with `python manage.py test apps.chat.tests` because the new tests have not yet been executed.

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
- `python manage.py test apps.chat.tests` passed 13 tests in the current development history.
- Manual account login from Flutter Web succeeded on 26 November 2026.
- Manual authenticated conversation/message requests succeeded, including user-message creation (`201 Created`).
- Added `apps/chat/responders.py` with the Phase 1 `SimpleResponder`.
- `MessageListCreateView` creates the assistant acknowledgement in the same transaction as the user message.
- Added API tests for the complete exchange and rejection of client-created `ASSISTANT`/`SYSTEM` messages.
- Runtime test execution is pending in an environment with the backend requirements installed.

## Related Documentation

- [Repository README](../../../README.md)
- [Project Overview](../../PROJECT_OVERVIEW.md)
- [Application Architecture](../../ARCHITECTURE.md)
- [Backend Architecture](../ARCHITECTURE.md)
- [Development Roadmap](../../DEVELOPMENT_ROADMAP.md)
