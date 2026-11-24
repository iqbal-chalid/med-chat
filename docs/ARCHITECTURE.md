# MedChat — Architecture

## 1. Overview

MedChat follows a feature-first Flutter architecture with a separation of responsibilities between the application, core infrastructure, and individual features.

The architecture aims to:

- Keep UI code separate from business logic.
- Make application features independently maintainable.
- Support local persistence and future backend integration.
- Allow AI-generated interactive UI through A2UI.
- Keep healthcare business logic independent of AI conversation logic.

The architecture will evolve as the application grows. Not every feature needs to implement all architectural layers from the beginning.

## 2. Technology Stack

| Technology        | Responsibility                              |
| ----------------- | ------------------------------------------- |
| Flutter / Dart    | Application UI and client                   |
| Material 3        | Application design foundation               |
| GoRouter          | Navigation and routing                      |
| flutter_bloc      | State management using Cubit                |
| Drift             | Local SQLite database                       |
| SharedPreferences | Lightweight application preferences         |
| A2UI              | Structured interactive UI rendering         |
| Widgetbook        | Component development and visual inspection |

## 3. High-Level Architecture

The application is organized into three main areas:

```text
lib/
├── app/
├── core/
└── features/
```

### app/

Contains application-level configuration and composition.

Responsibilities include:

- Application entry point and root widget.
- Route configuration.
- Dependency injection and application-wide setup.

### core/

Contains shared infrastructure and functionality used across multiple features.

Examples:

- Theme and application colors.
- Local database.
- Application preferences.
- A2UI integration.
- Shared utilities and reusable components.

### features/

Contains application-specific functionality organized by feature.

Current and planned features include:

- Chat
- Doctors
- Appointments
- Patient profile

Each feature should own its relevant models, state management, UI, and business logic.

## 4. Current Project Structure

The following represents the current implemented structure at a high level:

```text
lib/
├── app/
│   ├── app.dart
│   ├── router.dart
│   └── di/
│
├── core/
│   ├── a2ui/
│   │   └── components/
│   │       └── doctor_card/
│   ├── database/
│   │   ├── app_database.dart
│   │   └── tables/
│   │       ├── conversations.dart
│   │       └── messages.dart
│   ├── storage/
│   │   └── preferences_service.dart
│   └── theme/
│
└── features/
    └── chat/
        ├── models/
        │   └── chat_message.dart
        └── presentation/
            ├── cubit/
            │   ├── chat_cubit.dart
            │   └── chat_state.dart
            ├── pages/
            │   └── chat_page.dart
            └── widgets/
                ├── chat_app_bar.dart
                ├── message_bubble.dart
                ├── message_input.dart
                └── message_list.dart
```

This is a representative structure, not an exhaustive listing of every project file.

## 5. State Management

The application uses `flutter_bloc`, with Cubit as the preferred state management approach.

Cubit provides a simple way to manage feature state without requiring event classes.

### 5.1 Cubit responsibilities

A Cubit:

- Holds and exposes the current feature state.
- Provides methods for user actions.
- Applies business logic.
- Emits new states when data changes.

Widgets should display state and forward user interactions to the Cubit rather than directly managing feature data.

### 5.2 Chat example

The current chat architecture follows this structure:

```text
ChatPage
   |
   v
ChatCubit
   |
   v
ChatState
   |
   v
Chat UI
```

`ChatCubit` manages chat messages and provides operations such as:

- `addUserMessage()`
- `newChat()`

`ChatState` contains the current message list.

The UI uses:

- `BlocProvider` to provide the Cubit.
- `BlocBuilder` or `BlocConsumer` to react to state changes.
- `BlocListener` functionality when side effects are needed.

The current implementation uses in-memory state. Chat persistence has not yet been connected to Drift.

## 6. Data Persistence

MedChat uses Drift for structured local data and SharedPreferences for lightweight application settings.

### 6.1 Drift database

The database foundation is located in:

```text
core/database/
├── app_database.dart
└── tables/
    ├── conversations.dart
    └── messages.dart
```

Two tables are currently defined:

**Conversations**

Stores conversation information, including:

- Conversation ID.
- Title.
- Creation timestamp.
- Last update timestamp.

**Messages**

Stores individual conversation messages, including:

- Message ID.
- Conversation ID.
- Role.
- Content.
- Creation timestamp.
- Message status.

Relationship:

```text
Conversations
     |
     | 1-to-many
     |
     v
  Messages
```

Messages reference their parent conversation through a foreign key. Deleting a conversation cascades to its messages.

The database foundation and basic database operations have been implemented and tested.

### 6.2 SharedPreferences

`PreferencesService` handles lightweight application preferences.

Current preferences include:

- Theme mode.
- Onboarding completion.
- Language code.

SharedPreferences should not be used for structured relational data such as conversations and messages.

### 6.3 Planned repository layer

The next step is to introduce a repository between ChatCubit and the database.

The intended data flow is:

```text
ChatPage
   |
   v
ChatCubit
   |
   v
ChatRepository
   |
   v
AppDatabase (Drift)
```

Responsibilities:

- ChatPage: display chat data and forward user interactions.
- ChatCubit: manage chat state and coordinate operations.
- ChatRepository: provide an abstraction for chat data access.
- AppDatabase: persist structured data locally.

This repository layer is planned and is not yet implemented.

## 7. A2UI Integration

MedChat explores A2UI (Agent-to-User Interface) to support structured interactive UI generated from conversational context.

A2UI provides a way to describe UI components as structured data rather than requiring the AI to generate arbitrary Flutter code.

The current integration includes:

- `a2ui_core`.
- `a2ui_flutter`.
- A2UI message processing using `MessageProcessor`.
- The standard `basicCatalog()`.
- `A2uiSurface` for rendering.
- A custom native Flutter `DoctorCard` component.

A2UI examples are available in the separate Widgetbook application.

### 7.1 Intended architecture

The future integration is expected to follow this general flow:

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

The complete AI-to-A2UI workflow is not yet implemented.

### 7.2 Component catalog

The component catalog provides the available UI components that can be rendered through A2UI.

MedChat can use standard A2UI components and extend the catalog with custom components when needed.

Custom components should be implemented as reusable Flutter widgets where appropriate.

`DoctorCard` is an example of a custom native Flutter component.

## 8. Widgetbook

Widgetbook is maintained as a separate Flutter application under:

```text
widgetbook/
```

It uses the main MedChat project as a local path dependency.

Its purpose is to provide an isolated environment for developing, previewing, and inspecting UI components.

Current demos include:

- A2UI Text.
- A2UI Button.
- A2UI Card.
- Native DoctorCard.

Widgetbook uses manual registration of folders, components, and use cases in its `main.dart`.

It also includes viewport and Material theme addons for visual inspection across different screen sizes.

Widgetbook is a development tool and is not part of the production application runtime.

See [WIDGETBOOK.md](WIDGETBOOK.md) for setup and usage instructions.

## 9. Testing Strategy

Testing is organized around the responsibilities of each layer.

### Unit tests

Test individual classes and business logic independently.

Examples:

- ChatCubit state transitions.
- Database operations.
- Preferences service behavior.

### Widget tests

Test individual Flutter widgets and their interactions.

Examples:

- DoctorCard rendering.
- Button interactions.
- Message UI behavior.

### Integration tests

Future integration tests can cover complete workflows across multiple application layers.

Examples:

- Creating and loading conversations.
- Sending and persisting messages.
- Rendering interactive A2UI responses.

Tests should focus on meaningful behavior rather than simply increasing test coverage numbers.

## 10. Future Architectural Considerations

As the project develops, the architecture may introduce:

- ChatRepository and other feature repositories.
- Data sources for local and remote data.
- Domain entities and use cases where business complexity justifies them.
- Dependency injection for feature services.
- AI service abstraction.
- Backend API integration.
- Doctor and appointment domain models.
- Authentication and patient data security.
- More comprehensive A2UI integration.

These are future architectural directions, not requirements to introduce every layer immediately.

The guiding principle is to keep the architecture understandable and introduce additional abstractions when they provide real value.

## 11. Architectural Principles

The following principles guide MedChat development:

1. **Feature-first organization:** Group code by application feature.
2. **Separation of concerns:** Keep UI, state management, and data access responsibilities distinct.
3. **Incremental architecture:** Introduce abstractions when the project needs them.
4. **Reusable components:** Build UI components that can be independently developed and tested.
5. **Testability:** Keep business logic independent of Flutter widget implementation where practical.
6. **Data ownership:** Keep structured persistent data in the database rather than UI state.
7. **AI separation:** Do not make healthcare business rules dependent on a particular AI model or provider.
8. **Safety and privacy:** Treat healthcare-related information as sensitive and design appropriate safeguards before handling real patient data.

---

For implementation progress, see [DEVELOPMENT_ROADMAP.md](DEVELOPMENT_ROADMAP.md).

For the product vision and scope, see [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md).
