# MedChat Flutter Client

## Purpose

The Flutter app is intended to evolve into the generic client runtime for a universal, server-driven conversational application platform. It should render supported GENUI components, apply server-provided theme/branding configuration, collect user interactions, and provide native/device capabilities.

Business rules and business-specific workflow definitions belong on the backend. A new business case should normally use existing Flutter capabilities rather than require a new business-specific Flutter page. Flutter changes remain necessary when the generic widget catalog or native capability set must expand.

## Requirements

Use Flutter and Dart versions compatible with `pubspec.yaml`.

## Getting started

```powershell
flutter pub get
flutter run -d chrome
```

List devices:

```powershell
flutter devices
flutter emulators
```

## Development checks

```powershell
flutter analyze
flutter test
```

Regenerate Drift code after database schema changes:

```powershell
dart run build_runner build --delete-conflicting-outputs
```

## Development API URLs

| Runtime              | API base URL            |
| -------------------- | ----------------------- |
| Chrome / Flutter Web | `http://127.0.0.1:8000` |
| Windows desktop      | `http://127.0.0.1:8000` |
| Android Emulator     | `http://10.0.2.2:8000`  |

These are local development settings. Production must use HTTPS and environment-appropriate server configuration.

## Current implementation

### Authentication

- Demo and Account login modes.
- `AuthCubit` with separate demo and remote repositories.
- Account login through Django JWT API.
- Session metadata in SharedPreferences.
- JWT tokens in `flutter_secure_storage`.
- Dio `ApiClient` with access-token attachment.

### Main navigation

The authenticated application uses a persistent Material 3 bottom navigation bar with four destinations:

| Destination | Route      | Responsibility                                                                                                                      | Current status                                                                                     |
| ----------- | ---------- | ----------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------- |
| **Chat**    | `/chat`    | Conversational interface and access to conversation history. History is part of Chat, not a separate bottom-navigation destination. | Existing chat functionality is retained. The Chat toolbar does not provide logout.                 |
| **Ongoing** | `/ongoing` | View active work and previously completed workflow activity.                                                                        | UI placeholder with **Active** and **History** tabs; workflow data integration is not implemented. |
| **Actions** | `/actions` | Discover capabilities that users can initiate directly.                                                                             | UI placeholder; the Action Registry and action execution are not implemented.                      |
| **Profile** | `/profile` | View account information and access logout.                                                                                         | Displays the current account information and provides logout. Settings are not implemented.        |

The navigation is implemented by `app/router.dart` and `app/navigation/main_shell.dart`. GoRouter's `StatefulShellRoute.indexedStack` keeps each destination in its own navigation branch and preserves branch state while users switch destinations. Selecting the already-active destination returns that branch to its initial route.

The **Ongoing** label is user-facing terminology. The underlying domain concept remains the workflow instance described in `docs/platform/APPLICATION_WORKFLOW_MODEL.md`; it is not a system-health or service-monitoring page.

The Chat page remains the primary conversational experience. This navigation change does not replace or redesign its message list, message input, conversation handling, or AI response flow. Logout is accessed from Profile rather than the Chat toolbar.

### Chat

- `ChatRepository` abstraction.
- Demo mode uses `DriftChatRepository`.
- Account mode uses remote Django chat repository/data source.
- String conversation IDs at the domain boundary.
- USER and ASSISTANT messages render as chat bubbles; SYSTEM messages are filtered from normal chat display.
- Optimistic display of user message while sending.
- `ChatState.isSending` controls the typing indicator and input/send availability.
- Current Dio settings: connect timeout 15 seconds, send timeout 30 seconds, receive timeout 120 seconds.

### UI exploration

- Material 3 theme and centralized colors/theme files.
- A2UI processor/catalog exploration.
- Native DoctorCard component.
- UI Playground.
- Separate Widgetbook application.

## Current AI exchange behavior

In Account mode, Flutter submits a USER message to Django. Django invokes the configured responder and persists an ASSISTANT response. Flutter then reloads messages and conversation summaries. The local Gemma responder can take considerably longer than a normal API request; the sending indicator remains visible while the request is running.

This is still a basic text response exchange. The canonical AI Response Contract, action/workflow orchestration, and live server-driven GENUI rendering are not yet implemented.

## Long-term client responsibilities

- Render generic chat and supported GENUI components.
- Apply bounded server-provided branding/theme tokens.
- Submit structured component events and user inputs.
- Handle loading, empty, error, unsupported-component, and offline states.
- Maintain compatibility with versioned server UI definitions.
- Keep business rules and domain-specific workflow decisions out of Flutter.

## Current limitations and follow-ups

- No completed server-driven theme/configuration API.
- No complete dynamic server-driven GENUI workflow rendering in live chat.
- No workflow/action protocol yet.
- Token refresh and expired-session recovery require further work.
- Retry/idempotency behavior for failed AI responses requires design.
- Starting/switching conversations during an in-flight request should be reviewed.
- Android device/emulator verification should complement Chrome testing.
- Registration/password reset and healthcare domain workflows are not complete.

## Related documentation

- [Project Overview](../PROJECT_OVERVIEW.md)
- [Architecture](../ARCHITECTURE.md)
- [UI Guidelines](../UI_GUIDELINES.md)
- [Widgetbook](../WIDGETBOOK.md)
- [Documentation Index](../README.md)
- [Project Overview](../PROJECT_OVERVIEW.md)
- [Development Roadmap](../DEVELOPMENT_ROADMAP.md)
- [Platform Specifications](../platform/README.md)
- [Backend Services](../backends/README.md)
- [Django Backend](../backends/django_chat/README.md)
