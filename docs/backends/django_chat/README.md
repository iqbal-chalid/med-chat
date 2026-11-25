# Django Chat Backend

This directory contains MedChat's first backend service, built with Django and Django REST Framework. It currently provides CRUD APIs for conversations and messages.

The service starts as a modular monolith. Chat functionality is organized in the `apps.chat` Django application.

## Current Status

Implemented:
- Django project configuration in `config/`.
- Chat app in `apps/chat/`.
- Conversation and Message models.
- Model serializers.
- Conversation list/create and detail APIs.
- Nested message list/create and message detail APIs.
- Django Admin registration for both models.
- Manual CRUD verification using `curl`.

Not yet implemented:
- Authentication and authorization.
- Per-user query filtering and ownership checks.
- Automated Django tests.
- AI model integration.
- Flutter client integration and local/remote synchronization.
- Production deployment hardening.

**Do not expose this development API publicly or use it with real patient data in its current state.**

## Project Structure

```text
backends/django_chat/
├── config/                 # Django project settings and root URLs
├── apps/
│   └── chat/
│       ├── migrations/
│       ├── admin.py
│       ├── apps.py
│       ├── models.py
│       ├── serializers.py
│       ├── urls.py
│       └── views.py
├── requirements/           # Python dependency files
├── manage.py
└── .venv/                  # Local virtual environment; do not commit
```

## Development Setup

Use the Python virtual environment created for this service. From this directory, activate it in Windows CMD:

```cmd
.venv\Scripts\activate
```

Install dependencies according to the requirement file(s) in `requirements/`. The dependency filenames are intentionally not assumed here; use the files present in the repository.

Apply migrations:

```cmd
python manage.py migrate
```

Start the development server:

```cmd
python manage.py runserver
```

The API is mounted under `/api/`. In the current local setup, requests have been made against `http://localhost/`.

## Data Models

### Conversation

| Field | Type / behavior |
|---|---|
| `id` | UUID primary key, generated automatically |
| `external_user_id` | String identity placeholder supplied by the current development client |
| `title` | Optional/blank string |
| `created_at` | Automatically set on creation |
| `updated_at` | Automatically updated on save |

### Message

| Field | Type / behavior |
|---|---|
| `id` | UUID primary key, generated automatically |
| `conversation` | Foreign key to Conversation; cascade deletion; reverse name `messages` |
| `role` | `USER`, `ASSISTANT`, or `SYSTEM` |
| `content` | Text field; blank values allowed by the current model |
| `payload` | Nullable JSON field for structured message data |
| `created_at` | Automatically set on creation |

Messages are ordered by `created_at`. A composite index on `(conversation, created_at)` supports chronological retrieval within a conversation. Deleting a conversation cascades to its messages.

## API Endpoints

The root `config/urls.py` includes `apps.chat.urls` under `api/`.

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/conversations/` | List conversations |
| POST | `/api/conversations/` | Create a conversation |
| GET | `/api/conversations/{conversation_id}/` | Retrieve a conversation |
| PUT | `/api/conversations/{conversation_id}/` | Full update |
| PATCH | `/api/conversations/{conversation_id}/` | Partial update |
| DELETE | `/api/conversations/{conversation_id}/` | Delete a conversation |
| GET | `/api/conversations/{conversation_id}/messages/` | List messages for a conversation |
| POST | `/api/conversations/{conversation_id}/messages/` | Create a message in a conversation |
| GET | `/api/messages/{message_id}/` | Retrieve a message |
| PUT | `/api/messages/{message_id}/` | Full update |
| PATCH | `/api/messages/{message_id}/` | Partial update |
| DELETE | `/api/messages/{message_id}/` | Delete a message |

### Create a conversation

```cmd
curl -X POST http://localhost/api/conversations/ -H "Content-Type: application/json" -d "{\"external_user_id\":\"user-123\",\"title\":\"Message API test\"}"
```

The response includes the generated conversation UUID. Use that UUID in nested message URLs.

### Create a message

```cmd
curl -i -X POST http://localhost/api/conversations/{conversation_id}/messages/ -H "Content-Type: application/json" -d "{\"role\":\"USER\",\"content\":\"I have a headache.\",\"payload\":null}"
```

The parent conversation is taken from the URL and assigned by the view. The client does not send `conversation` in the JSON body because that serializer field is read-only.

### List messages

```cmd
curl -i http://localhost/api/conversations/{conversation_id}/messages/
```

### Retrieve a message

```cmd
curl -i http://localhost/api/messages/{message_id}/
```

For updates, use `PATCH` with only the fields to change, or `PUT` with all writable fields. `DELETE` normally returns `204 No Content` when successful.

Replace `{conversation_id}` and `{message_id}` with actual UUID values before running commands. Do not type the braces or placeholder names literally in Windows CMD.

## Serializer Behavior

`ConversationSerializer` exposes:
- `id`
- `external_user_id`
- `title`
- `created_at`
- `updated_at`

The ID and timestamps are read-only. `external_user_id` is currently writable for development and must not be treated as verified identity.

`MessageSerializer` exposes:
- `id`
- `conversation`
- `role`
- `content`
- `payload`
- `created_at`

The ID, conversation, and creation timestamp are read-only. The nested create view assigns `conversation` from the URL.

## Important Security Limitations

The current API has no authentication or ownership authorization. In particular:
- A client can submit an arbitrary `external_user_id` when creating a conversation.
- Conversation list/detail views are not scoped to an authenticated user.
- Message detail views are not scoped through an authorized parent conversation.

Before production use, authenticate each request, derive identity from verified credentials, scope every conversation and message operation to that identity, and add tests for unauthorized cross-user access. Authentication and authorization are separate requirements: identifying a requester does not automatically grant access to every record.

Do not use real patient data with this backend until security, privacy, clinical safety, and applicable regulatory requirements have been reviewed.

## Verification Record

On 25 November 2026, Conversation and Message CRUD endpoints were manually tested with `curl`. Successful responses included `201 Created`, `200 OK`, and `204 No Content`; deleted resources were checked for `404 Not Found` behavior where applicable.

Automated Django tests have not yet been added. Manual command-line checks are not a substitute for automated regression tests.

## Related Documentation

- [Repository README](../../../README.md)
- [Project Overview](../../PROJECT_OVERVIEW.md)
- [Application Architecture](../../ARCHITECTURE.md)
- [Backend Architecture](../ARCHITECTURE.md)
- [Development Roadmap](../../DEVELOPMENT_ROADMAP.md)
