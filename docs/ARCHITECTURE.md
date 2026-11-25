# MedChat — Architecture

## 1. Overview

MedChat uses a feature-first Flutter structure with separation between application composition, shared infrastructure, and feature-specific code.

The current architecture separates:
- Presentation widgets and pages.
- Cubit-based feature state management.
- Domain-facing repository contracts.
- Data implementations backed by local storage.

The architecture is intentionally incremental. Additional layers such as use cases, remote data sources, or dependency injection should be introduced when they solve a concrete problem.

## 2. Technology Stack

| Technology | Responsibility |
|---|---|
| Flutter / Dart | Application UI and client |
| Material 3 | UI foundation and theming |
| GoRouter | Navigation |
| `flutter_bloc` / Cubit | Feature state management |
| Drift | Local relational database |
| SharedPreferences | Lightweight local session and preference storage |
| A2UI | Structured interactive UI exploration |
| Widgetbook | Component development and visual inspection |

## 3. High-Level Structure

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

## 4. Authentication

Authentication is organized under `features/auth/`.

```text
features/auth/
├── data/
│   ├── datasources/
│   │   └── auth_session_storage.dart
│   └── repositories/
│       └── demo_auth_repository.dart
├── domain/
│   ├── models/
│   │   └── app_user.dart
│   └── repositories/
│       └── auth_repository.dart
└── presentation/
    ├── cubit/
    │   ├── auth_cubit.dart
    │   └── auth_state.dart
    └── pages/
        └── login_page.dart
```

### 4.1 Domain model

`AppUser` currently contains:
- `id`
- `username`
- `authMode`

`AuthMode` distinguishes `demo` and `account`. This distinction is used by the application to select the appropriate behavior and to identify demo-only UI actions.

### 4.2 Repository contract

`AuthRepository` defines:
- `signIn(...)`
- `restoreSession()`
- `signOut()`

`DemoAuthRepository` is the implemented repository. It accepts the demo credentials `demo` / `demo`, returns the stable local user ID `demo-user-001`, and stores the session through `AuthSessionStorage`.

The Account mode is not connected to a remote repository. `AuthRepository` is an abstraction that can support a future remote implementation; it does not mean remote authentication already exists.

### 4.3 Session storage and lifecycle

`AuthSessionStorage` uses SharedPreferences to store the user ID, username, and auth mode. At application startup, `AuthCubit.restoreSession()` asks the repository to restore a session. The root app listens to authentication state and navigates to the chat or login route.

Logout calls the repository's `signOut()` and clears the stored session. Local conversations are not deleted by logout.

**Security limitation:** SharedPreferences session data is a local prototype mechanism, not secure credential or token storage. A production remote-auth implementation must use an appropriate secure session strategy and server-side authorization.

## 5. Chat Feature Architecture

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

### 5.1 Chat model

`ChatMessage` represents a message with:
- ID.
- Sender (`user` or `assistant`).
- Content.
- Creation timestamp.

`ConversationSummary` represents a conversation with its ID, title, creation time, and last-updated time.

### 5.2 Repository contract

`ChatRepository` defines operations to:
- Get conversations for a user.
- Create a conversation.
- Get messages for a conversation.
- Add a message.
- Delete a conversation.
- Delete all conversations for a user.
- Reset demo data.

The contract keeps `ChatCubit` independent of Drift-specific query details.

### 5.3 Drift implementation

`DriftChatRepository` implements `ChatRepository` using `AppDatabase`.

Its current behavior includes:
- Filtering conversations by `userId`.
- Sorting conversations by `updatedAt` descending.
- Loading messages in chronological order.
- Persisting a message and updating its conversation timestamp.
- Deleting a conversation (with child-message cascade behavior configured in the database).
- Deleting conversations scoped to a user.
- Recreating a seeded demo conversation and sample messages inside a database transaction.

### 5.4 ChatCubit behavior

`ChatCubit` coordinates chat state and repository operations.

Current operations include:
- `initialize()`: load the user's conversations; seed demo data when the demo user has no conversations; create an empty conversation for a user with no existing conversations; otherwise open the most recently updated conversation.
- `addUserMessage()`: trim input, persist a non-empty user message, and reload messages and conversation summaries.
- `newChat()`: create and activate a new empty conversation.
- `resetDemoData()`: allow reset only for a demo user, recreate demo sample data, and reload the active conversation.

The chat UI displays loading and error states and exposes reset only for demo users.

The current chat implementation does not call an AI service. Persisted assistant messages in the initial demo conversation are seeded sample content.

## 6. Local Data Persistence

MedChat uses Drift for structured data and SharedPreferences for lightweight local values.

### 6.1 Database schema

The database is defined in `core/database/app_database.dart`.

Current schema version: **2**.

Tables:

**Conversations**
- `id`: auto-incrementing integer primary key.
- `userId`: conversation owner identifier; defaults to `demo-user-001` for existing/default demo data.
- `title`: conversation title.
- `createdAt`: creation timestamp.
- `updatedAt`: last-updated timestamp.

**Messages**
- `id`: auto-incrementing integer primary key.
- `conversationId`: foreign key to Conversations.
- `role`: message role.
- `content`: message content.
- `createdAt`: creation timestamp.
- `status`: message status, defaulting to `sent`.

Messages reference their parent conversation. The foreign key is configured with cascade deletion, and foreign-key enforcement is enabled before the database is opened.

### 6.2 Migration

Schema version 2 adds `userId` to Conversations. The migration adds the column when upgrading from a schema version earlier than 2. The column's default value assigns existing rows to the demo user ID.

Future schema changes must update the schema version and migration strategy, then regenerate Drift code as required.

### 6.3 User scoping

The repository filters conversation reads and bulk deletes by `userId`. The current demo uses `demo-user-001`.

This is local data organization, not a complete security boundary. A future remote backend must derive the authenticated user from the server-side session and authorize every conversation and message operation. It must not trust a client-provided user ID as proof of ownership.

### 6.4 Web configuration

`AppDatabase` configures Drift Web with:
- `sqlite3.wasm`
- `drift_worker.js`

The configured paths must match the actual web assets served by the Flutter Web application. A mismatch can cause the browser to receive fallback HTML instead of the expected worker or WASM asset.

## 7. Application Composition and Navigation

`MedChatApp` receives an initialized `SharedPreferences` instance from `main()`.

The root application:
- Creates the shared `AppDatabase` provider.
- Creates and provides `AuthCubit`.
- Restores the session after the authentication listener is mounted.
- Uses `BlocListener` to navigate to `chat` when authenticated and `login` when unauthenticated.
- Configures `MaterialApp.router` with `appRouter`.

Current routes:
- `/` — LoginPage.
- `/chat` — ChatPage.
- `/playground` — UiPlaygroundPage.

`ChatPage` obtains the authenticated user from `AuthCubit`, creates a `DriftChatRepository` using the shared database, and constructs a `ChatCubit` with the user's ID and demo-mode flag.

## 8. A2UI Integration

The current A2UI exploration includes:
- `a2ui_core` and `a2ui_flutter`.
- `MessageProcessor`.
- `basicCatalog()`.
- `A2uiSurface`.
- A custom native Flutter `DoctorCard`.

Widgetbook contains demonstrations for A2UI Text, Button, and Card, plus the native DoctorCard.

The intended future flow is:

```text
User
 |
 v
Chat UI
 |
 v
AI / Conversation Service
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

The complete AI-to-A2UI workflow is not currently connected to live chat messages.

## 9. Widgetbook

Widgetbook is a separate Flutter application under `med_chat/widgetbook/`. It uses the main application as a local path dependency and manually registers folders, components, and use cases.

Current use cases include A2UI Text, Button, Card, and native DoctorCard. The configured addons include viewport presets and the Material theme.

See [WIDGETBOOK.md](WIDGETBOOK.md) for setup and usage.

## 10. Testing Strategy and Current Verification

Use automated tests to verify meaningful behavior at the appropriate layer:
- Unit tests for Cubit and repository behavior.
- Database tests for persistence and relationships.
- Widget tests for rendering and interactions.
- Integration tests for end-to-end workflows as they are introduced.

On 25 November 2026, the developer reported:
- `flutter analyze`: no issues found.
- `flutter test`: all 16 tests passed.

The uploaded project archive did not include a `test/` directory, so this document records the reported verification result rather than listing individual test files or test cases.

## 11. Future Architectural Considerations

Potential next steps include:
- A remote authentication repository.
- API client and remote data sources.
- Secure token/session handling.
- Backend authorization and user-scoped API endpoints.
- Local/remote synchronization strategy.
- AI service abstraction and response streaming.
- A2UI message integration in the chat timeline.
- Doctor and appointment repositories and workflows.

These are future directions. The current implementation should remain understandable and working while each capability is introduced incrementally.

## 12. Architectural Principles

1. **Feature-first organization:** group code by application capability.
2. **Separation of concerns:** keep presentation, state, and data access distinct.
3. **Incremental architecture:** introduce abstractions when they provide practical value.
4. **Repository boundaries:** keep Cubits independent of storage implementation details.
5. **Data ownership:** scope local conversation access by user and enforce ownership again on the server in a remote system.
6. **AI separation:** keep healthcare business rules independent of a specific AI provider.
7. **Testability:** verify meaningful behavior at each layer.
8. **Safety and privacy:** do not use real patient data in the prototype; design safeguards before production use.

---

For implementation progress, see [DEVELOPMENT_ROADMAP.md](DEVELOPMENT_ROADMAP.md). For product direction, see [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md).
