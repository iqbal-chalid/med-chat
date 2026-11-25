# MedChat — Application Architecture

## 1. Overview

MedChat is organized as a single repository containing a Flutter client and backend services. The Flutter client uses a feature-first structure with separation between application composition, shared infrastructure, and feature-specific code. The first backend is a Django REST Framework modular monolith located in `backends/django_chat/`.

The client and backend currently have separate persistence implementations. The Flutter app uses Drift locally; the Django service exposes remote Conversation and Message APIs. They are not connected yet, and no synchronization contract has been implemented.

For repository-level backend decisions, see [Backend Architecture](backends/ARCHITECTURE.md).

## 2. Technology Stack

| Area | Technology | Responsibility |
|---|---|---|
| Client | Flutter / Dart | Application UI and client behavior |
| Client theme | Material 3 | UI foundation and theming |
| Navigation | GoRouter | Client navigation |
| Client state | `flutter_bloc` / Cubit | Feature state management |
| Local persistence | Drift / SQLite | Local relational data |
| Local session/preferences | SharedPreferences | Demo session and lightweight values |
| Dynamic UI | A2UI | Structured interactive UI exploration |
| Component development | Widgetbook | Component development and visual inspection |
| Backend | Django / Django REST Framework | REST API and application data access |
| Backend ORM | Django ORM | Backend model persistence |

## 3. Repository-Level Structure

```text
med-chat/
├── med_chat/                       # Flutter client
│   └── widgetbook/                 # Separate Widgetbook application
├── backends/
│   └── django_chat/                # First backend service
│       ├── config/                 # Django project configuration
│       ├── apps/
│       │   └── chat/               # Conversation and Message functionality
│       ├── requirements/
│       └── manage.py
├── docs/
├── tools/
├── backups/
└── README.md
```

The backend service directory uses the `{technology}_{service}` naming convention. The repository uses the plural `backends/` parent so additional services can be added if justified; no additional backend services have been implemented or committed as part of the current scope.

## 4. Flutter Client Architecture

The Flutter app uses a feature-first structure:

```text
lib/
├── app/
├── core/
└── features/
    ├── auth/
    ├── chat/
    └── playground/
```

### `app/`

Application-level composition:
- Root application widget.
- Route configuration.
- Application-wide providers and setup.

### `core/`

Shared infrastructure:
- Theme and colors.
- Drift database and tables.
- Preferences and storage utilities.
- A2UI integration and shared components.

### `features/`

Feature-specific models, repositories, state management, and UI:
- `auth`: demo authentication and session lifecycle.
- `chat`: conversations, messages, local persistence, and chat UI.
- `playground`: UI experimentation.

Doctors and appointments are future feature areas.

## 5. Flutter Authentication

Authentication is organized under `features/auth/`.

`AppUser` currently contains an ID, username, and `authMode`. `AuthMode` distinguishes `demo` and `account`.

`AuthRepository` defines `signIn(...)`, `restoreSession()`, and `signOut()`. `DemoAuthRepository` is the implemented repository. It accepts the demo credentials `demo` / `demo`, returns the stable local user ID `demo-user-001`, and stores the session through `AuthSessionStorage`.

The Account mode is not connected to remote authentication. `AuthRepository` is an abstraction that can support a future remote implementation; it does not mean remote authentication already exists.

`AuthSessionStorage` uses SharedPreferences to store the user ID, username, and auth mode. At startup, `AuthCubit.restoreSession()` asks the repository to restore a session. The root app listens to authentication state and navigates to the chat or login route. Logout clears the stored session; local conversations are not deleted by logout.

**Security limitation:** SharedPreferences session data is a local prototype mechanism, not secure credential or token storage.

## 6. Flutter Chat Feature

The chat feature is organized around a repository contract and a Cubit:

```text
ChatPage
   |
   v
ChatCubit <----> ChatState
   |
   v
ChatRepository
   |
   v
DriftChatRepository
   |
   v
AppDatabase (Drift)
```

`ChatRepository` defines operations to get conversations for a user, create a conversation, get messages, add a message, delete conversations, and reset demo data. `DriftChatRepository` implements the contract using `AppDatabase`.

Current behavior includes filtering conversations by local `userId`, sorting conversations by `updatedAt` descending, loading messages chronologically, persisting messages, updating conversation timestamps, cascading deletion, and recreating seeded demo data in a transaction.

`ChatCubit` initializes the active conversation, adds non-empty user messages, starts a new chat, and supports demo-only data reset. The current chat does not call an AI service. Assistant messages in the initial demo conversation are seeded sample content.

## 7. Flutter Local Data Persistence

MedChat uses Drift for structured data and SharedPreferences for lightweight local values.

The Drift schema version documented by the uploaded Flutter project is **2**.

### Conversations
- `id`: auto-incrementing integer primary key.
- `userId`: local conversation owner identifier; existing/default demo data uses `demo-user-001`.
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

Messages reference their parent conversation. The foreign key is configured with cascade deletion, and foreign-key enforcement is enabled before the database is opened.

Schema version 2 adds `userId` to Conversations. Future schema changes must update the schema version and migration strategy, then regenerate Drift code as required.

The repository filters conversation reads and bulk deletes by `userId`. This is local data organization, not a security boundary. The backend must independently authenticate and authorize remote requests.

For Flutter Web, `AppDatabase` configures Drift with `sqlite3.wasm` and `drift_worker.js`. Configured paths must match the actual served assets.

## 8. Django Backend Architecture

The backend is located at `backends/django_chat/` and uses Django with Django REST Framework. It currently starts as a modular monolith: one Django project with application functionality organized under `apps/`.

```text
backends/django_chat/
├── config/                       # Django project settings and root URLs
├── apps/
│   └── chat/
│       ├── models.py
│       ├── serializers.py
│       ├── views.py
│       ├── urls.py
│       └── admin.py
├── requirements/
└── manage.py
```

The current Django app is `apps.chat`. The project-level URL configuration includes the chat app under `/api/`.

### 8.1 Conversation model

The current `Conversation` model contains:
- `id`: UUID primary key generated by Django.
- `external_user_id`: string identifier supplied by the API client for the current development workflow.
- `title`: optional/blank conversation title.
- `created_at`: creation timestamp.
- `updated_at`: automatically updated timestamp.

### 8.2 Message model

The current `Message` model contains:
- `id`: UUID primary key generated by Django.
- `conversation`: foreign key to `Conversation`, with `on_delete=models.CASCADE` and `related_name="messages"`.
- `role`: one of `USER`, `ASSISTANT`, or `SYSTEM`.
- `content`: text content; blank values are allowed by the current model.
- `payload`: nullable/blank JSON field for structured message data.
- `created_at`: creation timestamp.

Messages are ordered by `created_at`. A composite index on `conversation` and `created_at` supports conversation-scoped chronological retrieval. Deleting a conversation cascades to its messages.

### 8.3 Serializers and views

`ConversationSerializer` exposes `id`, `external_user_id`, `title`, `created_at`, and `updated_at`; the ID and timestamps are read-only. `external_user_id` is currently writable for development and must not be trusted as authenticated identity.

`MessageSerializer` exposes `id`, `conversation`, `role`, `content`, `payload`, and `created_at`. The ID, conversation, and creation timestamp are read-only. The nested message creation view obtains the conversation from the URL and assigns it in `perform_create()`.

The API uses DRF generic views:
- `ListCreateAPIView` for conversation collection and nested message collection.
- `RetrieveUpdateDestroyAPIView` for conversation and message detail resources.

### 8.4 Current API routes

| Method | Route | Behavior |
|---|---|---|
| GET, POST | `/api/conversations/` | List or create conversations |
| GET, PUT, PATCH, DELETE | `/api/conversations/{pk}/` | Retrieve, fully update, partially update, or delete a conversation |
| GET, POST | `/api/conversations/{conversation_id}/messages/` | List or create messages for a conversation |
| GET, PUT, PATCH, DELETE | `/api/messages/{pk}/` | Retrieve, fully update, partially update, or delete a message |

The conversation ID for message creation is taken from the URL; the client does not submit the parent conversation ID in the POST body.

### 8.5 Backend security status

The current endpoints are development endpoints. Authentication and explicit permission/ownership filtering have not been implemented. The conversation collection currently queries all conversations, and the message detail view currently queries all messages. A client-supplied `external_user_id` is not a trustworthy identity assertion.

Before exposing the API beyond a controlled development environment:
- Select and implement an authentication provider or trusted authentication mechanism.
- Verify credentials/tokens on the server.
- Derive the requester identity from the verified principal, not request data.
- Restrict conversation list/detail operations to the authenticated owner.
- Restrict message list/create/detail/update/delete operations through the owning conversation.
- Add automated tests for cross-user access denial.

See [Backend Architecture](backends/ARCHITECTURE.md) and [Django Backend Guide](backends/django_chat/README.md).

## 9. Current Frontend/Backend Boundary

The Flutter application continues to use its local Drift repository. The Django API exists separately and has not yet been connected to Flutter. No remote repository, HTTP client, token handling, synchronization, conflict resolution, or offline/online policy has been implemented.

The future integration should preserve a clear client data boundary, likely by introducing remote data sources behind the existing repository contract rather than coupling widgets or Cubits directly to HTTP details. The exact synchronization strategy remains undecided.

## 10. Application Composition and Navigation

`MedChatApp` receives an initialized `SharedPreferences` instance from `main()`.

The root application creates the shared `AppDatabase` provider, creates and provides `AuthCubit`, restores the session after the authentication listener is mounted, and uses `BlocListener` to navigate between login and chat. `MaterialApp.router` uses `appRouter`.

Current routes:
- `/` — LoginPage.
- `/chat` — ChatPage.
- `/playground` — UiPlaygroundPage.

`ChatPage` obtains the current local user from `AuthCubit`, creates a `DriftChatRepository`, and constructs a `ChatCubit` with the user's ID and demo-mode flag.

## 11. A2UI Integration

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

The complete AI-to-A2UI workflow is not currently connected to live chat messages. The current Django backend only provides conversation and message CRUD; it does not invoke an AI model or generate A2UI responses.

## 12. Widgetbook

Widgetbook is a separate Flutter application under `med_chat/widgetbook/`. It uses the main application as a local path dependency and manually registers folders, components, and use cases.

Current use cases include A2UI Text, Button, Card, and native DoctorCard. The configured addons include viewport presets and the Material theme. See [WIDGETBOOK.md](WIDGETBOOK.md).

## 13. Testing and Verification

Use automated tests to verify behavior at the appropriate layer:
- Flutter unit tests for Cubit and repository behavior.
- Flutter database tests for persistence and relationships.
- Flutter widget tests for rendering and interactions.
- Django model, serializer, and API tests.
- Integration tests for end-to-end workflows as they are introduced.

On 25 November 2026, the developer reported:
- Flutter `flutter analyze`: no issues found.
- Flutter `flutter test`: all 16 tests passed.
- Django Conversation CRUD and Message CRUD: manually exercised with `curl`, including successful create/list/retrieve/update/delete responses.

Automated Django test coverage has not yet been implemented. Manual `curl` verification must not be described as automated testing.

## 14. Architectural Principles

1. **Feature-first client organization:** group Flutter code by application capability.
2. **Separation of concerns:** keep presentation, state, and data access distinct.
3. **Modular monolith first:** keep the initial Django service internally modular; split services only when justified.
4. **Repository boundaries:** keep Cubits independent of storage and HTTP implementation details.
5. **Data ownership:** enforce local user scoping in the client and authoritative ownership checks in the backend.
6. **Identity integrity:** never treat a client-supplied user ID as proof of identity.
7. **AI separation:** keep healthcare business rules independent of a specific AI provider.
8. **Testability:** verify meaningful behavior at each layer.
9. **Safety and privacy:** do not use real patient data in the prototype; design safeguards before production use.

---

For implementation progress, see [DEVELOPMENT_ROADMAP.md](DEVELOPMENT_ROADMAP.md). For backend service direction, see [Backend Architecture](backends/ARCHITECTURE.md). For product direction, see [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md).
