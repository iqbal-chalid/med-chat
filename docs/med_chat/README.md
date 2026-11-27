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

| Runtime | API base URL |
|---|---|
| Chrome / Flutter Web | `http://127.0.0.1:8000` |
| Windows desktop | `http://127.0.0.1:8000` |
| Android Emulator | `http://10.0.2.2:8000` |

These are local development settings. Production must use HTTPS and environment-appropriate server configuration.

## Current implementation

### Authentication

- Demo and Account login modes.
- `AuthCubit` with separate demo and remote repositories.
- Account login through Django JWT API.
- Session metadata in SharedPreferences.
- JWT tokens in `flutter_secure_storage`.
- Dio `ApiClient` with access-token attachment.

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
- [Django Backend](../backends/django_chat/README.md)
