# MedChat

**MedChat** is a Flutter-based healthcare assistant prototype. Its longer-term direction is a chat-first experience that combines conversational assistance with structured interactive UI through A2UI (Agent-to-UI).

The repository contains a Flutter client and a Django REST Framework backend. Account authentication and the first authenticated chat API flow are integrated and have been manually exercised from Flutter Web. The current milestone is to complete ordinary, non-AI conversation management before adding automatic assistant response generation.

**Documentation status:** updated 26 November 2026 to reflect the implementation and verification recorded in the current development session. The documentation update does not include a fresh copy of the developer's local source tree; it is a documentation-only update package.

## Current Development Status

### Flutter application

- Flutter application foundation, Material 3 theme, and GoRouter navigation.
- Demo and Account login modes managed by `AuthCubit`.
- Demo authentication through `DemoAuthRepository`.
- Remote email/password authentication through `RemoteAuthRepository` and the Django login API.
- Session metadata stored with SharedPreferences; JWT access and refresh tokens stored with `flutter_secure_storage`.
- Centralized Dio `ApiClient` with an access-token interceptor for protected requests.
- Platform-aware API base URL configuration for Flutter Web, Windows, and Android Emulator development.
- Chat repository abstraction with local Drift and remote Django implementations.
- Chat repository selection based on the authenticated user's mode: Demo uses Drift; Account uses Django.
- String conversation IDs at the domain boundary. Drift's local integer IDs are converted to strings; Django conversation UUIDs remain strings.
- Remote conversation retrieval, message retrieval, and user-message creation.
- `USER` and `ASSISTANT` messages are mapped to chat bubbles; `SYSTEM` messages are filtered from the normal chat display.
- A2UI integration and component exploration, including a native `DoctorCard`.
- Separate Widgetbook application for component development.

### Django backend

- Django project package `config` under `backends/django_chat/`.
- Django apps `apps.accounts` and `apps.chat`.
- Django built-in User credentials mapped to application `Account` records through `AuthIdentity`.
- Email/password login and JWT access/refresh endpoints using Django REST Framework and SimpleJWT.
- Account identity included in JWT claims; conversation and message APIs are scoped to the authenticated account.
- Conversation and Message models with UUID primary keys.
- Conversation and Message CRUD endpoints, including nested message endpoints.
- Django Admin registration for inspecting and manually editing development conversations and messages.
- `SECRET_KEY` loaded from `.env`; `.env` is ignored by Git.

### Verified in the current development session

- Flutter Account login successfully reached Django and returned JWT credentials.
- The authenticated chat page retrieved the account's conversations and a conversation's messages.
- Flutter submitted a user message; Django returned `201 Created`; Flutter then retrieved the updated message list.
- A message manually changed to role `ASSISTANT` in Django Admin was displayed by Flutter as an assistant response.
- `SYSTEM` messages are filtered from the user-facing remote chat list by `RemoteChatRepository`.
- `flutter analyze` completed with no issues after the documented Flutter changes.
- `flutter test test/features/chat/presentation/cubit/chat_cubit_test.dart` passed all 5 tests.
- Backend ownership/security test suite was previously run with `python manage.py test apps.chat.tests`: 13 tests passed.

The HTTP request checks above are manual integration verification, not a complete automated Flutter/Django end-to-end test suite. Conversation creation, conversation switching, deletion, and persistence after a full browser reload still need explicit verification.

### Not yet implemented or not yet verified

- Full conversation history UI and switching between existing conversations.
- A complete account-level clear-all-conversations experience.
- Explicit verification of remote new-conversation creation and browser-reload restoration.
- Automatic assistant response generation. The `ASSISTANT` role identifies a response; it does not generate one.
- AI provider integration, prompt/context management, streaming, and AI service tests.
- Automatic Flutter token refresh and expired-session recovery. The refresh endpoint exists on Django, but the client interceptor currently only attaches the stored access token.
- Local/remote synchronization and offline conflict handling.
- Registration and password-reset screens/APIs in the Flutter client.
- End-to-end AI-driven A2UI rendering in the live chat flow.
- Doctor discovery, appointment workflows, and patient profile services.
- Production hardening and healthcare privacy/compliance review. These are deliberately deferred while local integration is being completed.

## Technology Stack

| Area | Technology | Responsibility |
|---|---|---|
| Frontend | Flutter, Dart | Cross-platform application |
| State management | `flutter_bloc` / Cubit | Feature state |
| Navigation | GoRouter | App navigation |
| UI | Material 3, `shadcn_flutter` | Application interface |
| HTTP client | Dio | API requests and request interceptors |
| Secure token storage | `flutter_secure_storage` | JWT access and refresh tokens on the client |
| Local database | Drift / SQLite | Demo conversations and messages |
| Lightweight local storage | SharedPreferences | Preferences and non-secret session metadata |
| Dynamic UI exploration | A2UI | Structured interactive UI exploration |
| Component development | Widgetbook | Component catalog and visual inspection |
| Backend | Django, Django REST Framework | Authentication and chat APIs |
| Token authentication | SimpleJWT | Access and refresh token handling |
| Backend persistence | Django ORM / SQLite in development | Accounts, conversations, and messages |

## Repository Structure

```text
med-chat/
├── med_chat/                         # Flutter frontend
│   ├── lib/
│   │   ├── app/                      # App composition and routes
│   │   ├── core/
│   │   │   ├── config/
│   │   │   ├── database/              # Drift
│   │   │   ├── network/               # Dio ApiClient
│   │   │   ├── storage/
│   │   │   └── theme/
│   │   └── features/
│   │       ├── auth/                  # Demo and remote authentication
│   │       ├── chat/                  # Local and remote chat repositories
│   │       └── playground/
│   └── widgetbook/                    # Separate Widgetbook application
├── backends/
│   └── django_chat/
│       ├── config/                    # Django project configuration
│       ├── apps/
│       │   ├── accounts/              # Account, AuthIdentity, JWT auth
│       │   └── chat/                  # Conversation and Message APIs
│       ├── requirements/
│       └── manage.py
├── docs/
└── README.md
```

## Getting Started

### Flutter application

From `med_chat/`:

```cmd
flutter pub get
flutter run -d chrome
```

Run checks:

```cmd
flutter analyze
flutter test
```

For the current Chrome development setup, `AppConfig.apiBaseUrl` resolves to `http://127.0.0.1:8000`. The Android Emulator configuration uses `http://10.0.2.2:8000`; an Android emulator has not yet been used for the integration verification described above.

### Django backend

From `backends/django_chat/`, activate the service virtual environment and run:

```cmd
py manage.py runserver 0.0.0.0:8000
```

Binding to `0.0.0.0` allows the development server to receive requests through the host loopback interface and from an Android Emulator when used. For Flutter Web, the API request is sent to `127.0.0.1:8000`.

The current development environment uses SQLite and `DEBUG=True`. See [Django Backend Guide](docs/backends/django_chat/README.md) for setup, authentication, endpoints, and development-only CORS configuration.

### Widgetbook

```cmd
cd med_chat\widgetbook
flutter pub get
flutter run
```

For Flutter Web, keep the Drift assets configured by `AppDatabase` aligned with the actual served `sqlite3.wasm` and `drift_worker.js` files.

## API Overview

All API routes are mounted under `/api/`.

| Method | Endpoint | Authentication | Purpose |
|---|---|---|---|
| POST | `/api/auth/login/` | Public | Authenticate by email/password; return JWT tokens and account ID |
| POST | `/api/auth/refresh/` | Public | Exchange a valid refresh token for a new access token |
| GET, POST | `/api/conversations/` | JWT | List or create conversations for the authenticated account |
| GET, PUT, PATCH, DELETE | `/api/conversations/{conversation_id}/` | JWT | Retrieve, update, or delete an owned conversation |
| GET, POST | `/api/conversations/{conversation_id}/messages/` | JWT | List or create messages within an owned conversation |
| GET, PUT, PATCH, DELETE | `/api/messages/{message_id}/` | JWT | Retrieve, update, or delete a message owned through its conversation |

A successful login response has the shape:

```json
{
  "access": "<access-token>",
  "refresh": "<refresh-token>",
  "account": {
    "id": "<account-uuid>"
  }
}
```

The login serializer requires one matching Django User for the submitted email. The application-level `Account` and `AuthIdentity` are created on first successful login when no identity mapping exists. There is no Flutter registration flow in the current implementation; test users are provisioned through Django administration or a controlled Django shell workflow.

## Message Roles

| Role | Meaning | Normal chat display |
|---|---|---|
| `USER` | Message written by the user | Visible as a user bubble |
| `ASSISTANT` | Message written by the assistant or a temporary human operator | Visible as an assistant bubble |
| `SYSTEM` | Internal instructions/context intended for backend or AI processing | Hidden from the normal chat UI |

The role identifies the speaker; it does not itself generate a response. An `ASSISTANT` response can currently be inserted manually through Django Admin for testing. Automatic assistant generation is a future milestone.

## Documentation

| Document | Description |
|---|---|
| [Project Overview](docs/PROJECT_OVERVIEW.md) | Product vision, scope, current capabilities, and limitations |
| [Application Architecture](docs/ARCHITECTURE.md) | Flutter architecture, auth, local/remote chat data flow, and backend boundary |
| [Backend Architecture](docs/backends/ARCHITECTURE.md) | Backend organization, identity model, service boundaries, and decisions |
| [Development Roadmap](docs/DEVELOPMENT_ROADMAP.md) | Completed work, current non-AI chat milestone, and upcoming work |
| [UI Guidelines](docs/UI_GUIDELINES.md) | Visual design and component conventions |
| [Widgetbook Guide](docs/WIDGETBOOK.md) | Widgetbook setup and component catalog workflow |
| [Flutter App Guide](docs/med_chat/README.md) | Commands and implementation notes for the Flutter app |
| [Backend Documentation Index](docs/backends/README.md) | Backend documentation entry point |
| [Widgetbook App Guide](docs/med_chat/widgetbook/README.md) | Widgetbook commands and use-case registration |
| [Django Backend Guide](docs/backends/django_chat/README.md) | Django setup, identity, authentication, API endpoints, and verification |

## Development Principles

- Build incrementally and keep each application runnable.
- Complete and verify non-AI chat functionality before integrating an AI provider.
- Keep the Flutter frontend and backend service boundaries explicit.
- Start the Django backend as a modular monolith; do not split services prematurely.
- Separate presentation, state management, and data access.
- Prefer Cubit for straightforward Flutter feature state management.
- Use repositories to isolate feature state from persistence and HTTP details.
- Do not trust client-supplied user IDs as proof of identity or ownership.
- Keep AI integration independent of chat persistence and healthcare business rules.
- Distinguish manual checks from automated test coverage.
- Treat healthcare-related information as sensitive.

## Healthcare Disclaimer

MedChat is a development prototype, not a medical device or a substitute for professional medical advice, diagnosis, or treatment. It must not present AI-generated information as a definitive diagnosis. Any future production implementation requires appropriate clinical safety, privacy, security, access-control, and regulatory review.
