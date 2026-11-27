# MedChat — Application Architecture

**Last updated:** 26 November 2026

## 1. Overview

MedChat is a single repository containing a Flutter client and backend services. The Flutter client uses a feature-first structure with separation between application composition, shared infrastructure, and feature-specific code. The current backend is a Django REST Framework modular monolith at `backends/django_chat/`.

The client has two chat data paths:

- Demo users use the local Drift database.
- Account users authenticate with Django and use remote Conversation and Message APIs.

The remote account chat flow is integrated. Phase 1 adds a backend `SimpleResponder` that persists a fixed assistant acknowledgement after each user message. AI response generation, GENUI rendering, conversation history selection, complete conversation management, automatic token refresh, and offline synchronization are not yet complete.

For backend structure and service boundaries, see [Backend Architecture](backends/ARCHITECTURE.md).

## 2. Technology Stack

| Area                  | Technology                     | Responsibility                                          |
| --------------------- | ------------------------------ | ------------------------------------------------------- |
| Client                | Flutter / Dart                 | Application UI and client behavior                      |
| Theme                 | Material 3                     | UI foundation and theming                               |
| Navigation            | GoRouter                       | Client navigation                                       |
| Client state          | `flutter_bloc` / Cubit         | Feature state management                                |
| HTTP client           | Dio                            | REST calls and interceptors                             |
| Client token storage  | `flutter_secure_storage`       | JWT access and refresh token storage                    |
| Local persistence     | Drift / SQLite                 | Demo conversations and messages                         |
| Session/preferences   | SharedPreferences              | Lightweight preferences and non-secret session metadata |
| Dynamic UI            | A2UI                           | Structured interactive UI exploration                   |
| Component development | Widgetbook                     | Component development and visual inspection             |
| Backend               | Django / Django REST Framework | Authentication and REST API                             |
| Token authentication  | SimpleJWT                      | JWT validation and token issuance                       |
| Backend ORM           | Django ORM                     | Account and chat persistence                            |

## 3. Repository-Level Structure

```text
med-chat/
├── med_chat/                       # Flutter client
│   └── widgetbook/                 # Separate Widgetbook application
├── backends/
│   └── django_chat/                # Django backend service
│       ├── config/                 # Django project configuration
│       ├── apps/
│       │   ├── accounts/           # Account and AuthIdentity
│       │   └── chat/               # Conversation and Message APIs
│       ├── requirements/
│       └── manage.py
├── docs/
└── README.md
```

Backend service directories follow the `{technology}_{service}` naming convention. The plural `backends/` parent permits future services when justified; only `django_chat` is currently implemented.

## 4. Flutter Client Architecture

The Flutter app uses a feature-first structure:

```text
lib/
├── app/
├── core/
│   ├── config/
│   ├── database/
│   ├── network/
│   ├── storage/
│   └── theme/
└── features/
    ├── auth/
    │   ├── data/
    │   ├── domain/
    │   └── presentation/
    ├── chat/
    │   ├── data/
    │   ├── domain/
    │   ├── models/
    │   └── presentation/
    └── playground/
```

### `app/`

Application composition, route configuration, and application-wide providers.

### `core/`

Shared infrastructure including theme, Drift database, preferences, network client configuration, and A2UI integration.

### `features/`

Feature-specific models, repositories, state management, and UI. Authentication and chat are the current application features; the playground is for UI experimentation.

## 5. Flutter Authentication

Authentication is organized under `features/auth/`.

`AppUser` contains an ID, username, and an authentication mode distinguishing `demo` and `account`. `AuthRepository` defines `signIn(...)`, `restoreSession()`, and `signOut()`.

Two repository implementations are selected by the authentication flow:

- `DemoAuthRepository` handles the local `demo` / `demo` path and local session.
- `RemoteAuthRepository` calls `AuthRemoteDataSource`, stores JWT tokens, stores account session metadata, and restores an Account session.

`AuthSessionStorage` uses SharedPreferences for non-secret session metadata. `AuthTokenStorage` uses `flutter_secure_storage` for access and refresh tokens. Do not store JWT values in ordinary SharedPreferences.

`AuthCubit` receives both repositories. The root `MedChatApp` composes the storage objects, one shared `ApiClient`, the auth data source, repositories, and the Cubit. A `BlocListener` responds to authentication state and navigates between LoginPage and ChatPage.

### 5.1 Login contract

The remote login request is:

```http
POST /api/auth/login/
Content-Type: application/json
```

```json
{
  "email": "user@example.com",
  "password": "<password>"
}
```

The successful response contains `access`, `refresh`, and `account.id`. The Account UUID is the application identity. The Django built-in User is the credential principal; `AuthIdentity` maps it to the application Account.

There is no Flutter registration or password-reset flow yet. Test users are provisioned through Django administration or a controlled backend shell workflow.

### 5.2 Dio and authentication interceptor

`ApiClient` creates a centralized Dio instance using the platform-aware API base URL. The request interceptor calls the injected access-token provider and adds:

```http
Authorization: Bearer <access-token>
```

The login and token-refresh endpoints are excluded from access-token injection. The same `ApiClient` instance is exposed through `RepositoryProvider` and reused by authentication and remote chat data sources.

The interceptor currently attaches the stored access token; it does not yet refresh an expired token automatically. The backend refresh endpoint exists, but client-side retry/refresh and expired-session recovery remain future work.

### 5.3 Development API URLs

| Runtime              | API base URL            |
| -------------------- | ----------------------- |
| Flutter Web / Chrome | `http://127.0.0.1:8000` |
| Windows desktop      | `http://127.0.0.1:8000` |
| Android Emulator     | `http://10.0.2.2:8000`  |

For local development, Django is started with `python manage.py runserver 0.0.0.0:8000`. Android cleartext HTTP and permissive CORS settings are development-only and must not be copied into production configuration.

## 6. Flutter Chat Feature

The feature is organized around `ChatRepository`, `ChatCubit`, and `ChatState`.

```text
ChatPage
   |
   v
ChatCubit <----> ChatState
   |
   v
ChatRepository
   |
   +---------------------------+
   |                           |
   v                           v
DriftChatRepository     RemoteChatRepository
   |                           |
   v                           v
AppDatabase (Drift)     RemoteChatDataSource
                               |
                               v
                         Shared ApiClient
                               |
                               v
                         Django REST API
```

`ChatPage` selects the repository using the current authenticated user's mode:

- Demo → `DriftChatRepository`.
- Account → `RemoteChatRepository`.

Cubits and widgets depend on the repository contract rather than Dio or Drift implementation details.

### 6.1 Chat repository contract

The repository contract supports:

- List conversations for a user context.
- Create a conversation.
- Retrieve messages for a conversation.
- Add a message.
- Delete one conversation.
- Delete all conversations for a user.
- Reset demo data.

Conversation IDs are `String` values in the shared domain. The local Drift implementation retains integer primary keys and converts them to/from strings at its boundary. Remote conversations use UUID strings supplied by Django.

### 6.2 Remote data flow

`RemoteChatDataSource` calls:

- `GET /api/conversations/`
- `POST /api/conversations/`
- `DELETE /api/conversations/{uuid}/`
- `GET /api/conversations/{uuid}/messages/`
- `POST /api/conversations/{uuid}/messages/`

`RemoteChatRepository` maps response JSON into `ConversationSummary` and `ChatMessage`. It maps `USER` to `MessageSender.user`, `ASSISTANT` to `MessageSender.assistant`, and filters `SYSTEM` messages from the ordinary chat display. `SYSTEM` records remain available in Django for future backend/AI context processing.

A remote user message is persisted by posting its role and content to the nested messages endpoint. The backend then invokes `SimpleResponder` and persists an `ASSISTANT` acknowledgement in the same database transaction. Flutter reloads the messages and receives both sides of the exchange. The API server derives the account owner from the JWT; Flutter does not submit a trusted account ID with chat requests. The create endpoint accepts only `USER` messages from the client; clients cannot change a user message role to `ASSISTANT`, and non-user messages are backend-controlled.

### 6.3 Current non-AI behavior and limitations

Implemented and manually verified:

- Retrieve the authenticated account's conversation list.
- Retrieve messages for a conversation.
- Create a user message and retrieve the updated message list.
- Display messages whose role is `ASSISTANT`; the backend now creates a simple acknowledgement automatically after a user message.
- Hide `SYSTEM` records from the normal Flutter chat UI.

Still in progress:

- Verify remote creation of a new conversation with a clean account/test case.
- Build a conversation history UI and allow switching between conversations.
- Add account conversation deletion and clear-all UI flows.
- Verify history restoration after a full browser reload.
- Add remote repository tests and more end-to-end coverage.

The New Chat action is present, and the remote repository implements conversation creation, but the create request still requires explicit integration verification. The history selection and deletion interface are not complete.

Phase 1 uses a fixed `SimpleResponder` acknowledgement. This is not AI: it does not interpret the user message or maintain conversational context. AI provider integration and structured GENUI responses remain future milestones.

## 7. Flutter Local Data Persistence

MedChat uses Drift for structured local demo data and SharedPreferences for lightweight values. The documented Drift schema version in the supplied project snapshot is **2**; the local schema continues to use integer IDs.

### Conversations

- `id`: auto-incrementing integer primary key.
- `userId`: local conversation owner identifier; the demo user uses `demo-user-001`.
- `title`: conversation title.
- `createdAt`: creation timestamp.
- `updatedAt`: last-updated timestamp.

### Messages

- `id`: auto-incrementing integer primary key.
- `conversationId`: foreign key to Conversations.
- `role`: message role.
- `content`: message content.
- `createdAt`: creation timestamp.
- `status`: message status, defaulting to `sent`.

Messages reference their parent conversation with cascade deletion. The local `userId` filter is organizational behavior, not a security boundary. The backend independently authenticates and authorizes remote operations.

For Flutter Web, `AppDatabase` configures Drift with `sqlite3.wasm` and `drift_worker.js`; configured paths must match the actual served assets.

## 8. Django Backend Architecture

The backend is a Django modular monolith under `backends/django_chat/`.

```text
backends/django_chat/
├── config/                       # Django settings and root URLs
├── apps/
│   ├── accounts/                 # Account, AuthIdentity, login and JWT
│   └── chat/                     # Conversation and Message models/APIs
├── requirements/
└── manage.py
```

### 8.1 Accounts and identity mapping

`Account` is the application-level identity and has a UUID primary key. `AuthIdentity` associates an Account with a provider and provider user ID. The current provider for Django credentials is `django`.

The built-in Django User model stores the username, email, password hash, and active status. The login serializer finds exactly one Django User matching the submitted email case-insensitively, authenticates the password, and rejects inactive or ambiguous users.

`get_account_for_django_user()` looks up the `AuthIdentity` using provider `django` and the Django User primary key. If it does not exist, the service creates an Account and AuthIdentity in a transaction. The identity mapping is therefore created on the first successful login, not by the Flutter client.

### 8.2 Conversation model

The current Conversation model contains:

- `id`: UUID primary key.
- `account`: foreign key to the application Account; set by backend ownership logic and read-only to the client.
- `title`: conversation title.
- `created_at`: creation timestamp.
- `updated_at`: update timestamp.

### 8.3 Message model

The current Message model contains:

- `id`: UUID primary key.
- `conversation`: foreign key to Conversation, with cascade deletion and reverse name `messages`.
- `role`: `USER`, `ASSISTANT`, or `SYSTEM`.
- `content`: message text.
- `payload`: nullable JSON field for structured message data.
- `created_at`: creation timestamp.

The `conversation` field is read-only in the serializer for nested creation; the view assigns the parent using the conversation in the URL.

### 8.4 API routes

| Method                  | Route                                 | Behavior                                                        |
| ----------------------- | ------------------------------------- | --------------------------------------------------------------- |
| POST                    | `/api/auth/login/`                    | Validate email/password and return JWT tokens plus Account UUID |
| POST                    | `/api/auth/refresh/`                  | Validate refresh token and return a new access token            |
| GET, POST               | `/api/conversations/`                 | List/create conversations for authenticated Account             |
| GET, PUT, PATCH, DELETE | `/api/conversations/{uuid}/`          | Operate on an owned conversation                                |
| GET, POST               | `/api/conversations/{uuid}/messages/` | List/create messages in an owned conversation                   |
| GET, PUT, PATCH, DELETE | `/api/messages/{uuid}/`               | Operate on a message owned through its conversation             |

### 8.5 Security and development configuration

Conversation and message querysets are scoped through the authenticated JWT account identity. Cross-account access is covered by backend security tests.

The current development environment intentionally retains `DEBUG=True` and SQLite. `SECRET_KEY` is loaded from `.env`, and `.env` is ignored by Git. Local CORS is permissive to support Flutter Web's changing development port. These are development choices, not production recommendations.

Production security review, deployment settings, HTTPS-only traffic, restrictive CORS, database deployment, logging, backups, and healthcare privacy/regulatory review are deferred until the end-to-end development workflow is complete.

## 9. Application Composition and Navigation

`main()` initializes Flutter bindings and SharedPreferences, then creates `MedChatApp`.

The root application composes:

- `AuthSessionStorage` and `AuthTokenStorage`.
- One shared `ApiClient` with an access-token provider.
- `AuthRemoteDataSource`.
- Demo and remote auth repositories.
- `AuthCubit`.
- Shared `AppDatabase` and `ApiClient` providers for descendant pages.

The shared ApiClient is used by remote chat data sources so authentication and chat requests use the same base URL and JWT interceptor.

Current application routes include:

- `/` — LoginPage.
- `/chat` — ChatPage.
- `/playground` — UiPlaygroundPage.

## 10. A2UI Integration

The current A2UI exploration includes `a2ui_core`, `a2ui_flutter`, `MessageProcessor`, `basicCatalog()`, `A2uiSurface`, and a custom native Flutter `DoctorCard`.

The intended future flow is:

```text
User
 |
 v
Flutter Chat UI
 |
 v
Chat / AI Backend
 |
 v
Structured A2UI Response
 |
 v
A2UI Message Processor
 |
 v
Component Catalog
 |
 v
A2UI Surface
 |
 v
Interactive Flutter UI
```

The complete AI-to-A2UI workflow is not connected to live chat. AI response generation has not started and is deferred until the non-AI conversation lifecycle is complete.

## 11. Widgetbook

Widgetbook is a separate Flutter application under `med_chat/widgetbook/`. It uses the main application as a local path dependency and manually registers folders, components, and use cases. Current use cases include A2UI Text, Button, Card, and native DoctorCard. See [WIDGETBOOK.md](WIDGETBOOK.md).

## 12. Testing and Verification

Verification recorded on 26 November 2026:

- `flutter analyze`: no issues found after the current client integration changes.
- `flutter test test/features/chat/presentation/cubit/chat_cubit_test.dart`: 5 tests passed.
- Flutter Web Account login and authenticated conversation/message requests were manually exercised against Django.
- Django request logs showed successful conversation list, message list, and message creation requests.
- The backend now persists an automatic `ASSISTANT` acknowledgement after a user message. Automated backend test execution and Flutter runtime verification for this change are pending.
- Backend `python manage.py test apps.chat.tests`: 13 tests passed in the previously completed backend security-test milestone.

The 5 Flutter tests are the ChatCubit test file, not a claim that every test in the repository has been run. Manual integration checks are not automated end-to-end tests.

## 13. Architectural Principles

1. **Feature-first client organization:** group Flutter code by application capability.
2. **Separation of concerns:** keep presentation, state, and data access distinct.
3. **Modular monolith first:** split backend services only when justified.
4. **Repository boundaries:** keep Cubits independent of storage and HTTP details.
5. **Data ownership:** enforce authoritative ownership in the backend.
6. **Identity integrity:** never treat a client-supplied user ID as proof of identity.
7. **AI separation:** keep healthcare business rules independent of a specific AI provider.
8. **Testability:** verify behavior at each layer and label manual tests accurately.
9. **Safety and privacy:** do not use real patient data in the prototype.

---

For implementation progress, see [DEVELOPMENT_ROADMAP.md](DEVELOPMENT_ROADMAP.md). For backend service direction, see [Backend Architecture](backends/ARCHITECTURE.md). For product direction, see [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md).
