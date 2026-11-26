# MedChat Flutter App

This directory contains the main Flutter application for MedChat. It supports a local Demo mode and a remote Account mode connected to the Django backend.

**Last updated:** 26 November 2026

## Requirements

- Flutter SDK compatible with the project's `pubspec.yaml`.
- Dart SDK compatible with the project's `pubspec.yaml`.

Check the `environment` section in `pubspec.yaml` for the exact Dart SDK constraint.

## Getting Started

From this directory:

```cmd
flutter pub get
flutter run -d chrome
```

List available devices and emulators:

```cmd
flutter devices
flutter emulators
```

Run on a specific device:

```cmd
flutter run -d <device_id>
```

## Development Commands

Analyze the application:

```cmd
flutter analyze
```

Run automated tests:

```cmd
flutter test
```

Run the focused ChatCubit tests:

```cmd
flutter test test/features/chat/presentation/cubit/chat_cubit_test.dart
```

Regenerate Drift code after changing database tables or schema definitions:

```cmd
dart run build_runner build --delete-conflicting-outputs
```

## Running with Django

Start the backend in a separate terminal from `backends/django_chat/`:

```cmd
py manage.py runserver 0.0.0.0:8000
```

The current platform-aware development API base URLs are:

| Flutter runtime | API URL |
|---|---|
| Chrome / Flutter Web | `http://127.0.0.1:8000` |
| Windows desktop | `http://127.0.0.1:8000` |
| Android Emulator | `http://10.0.2.2:8000` |

The Chrome development server can choose a different local port at each run. Django CORS is configured permissively for development to accommodate that changing browser origin. This is development-only; production must use a restrictive origin allowlist and HTTPS.

For Android local HTTP development, the Android manifest currently allows cleartext traffic. This must not be carried into a production configuration.

See [Django Backend Guide](../backends/django_chat/README.md) for API setup and [Application Architecture](../ARCHITECTURE.md) for the data flow.

## Current Implementation

### Authentication

- Login UI with Demo and Account mode selection.
- `AuthCubit` with separate demo and account repositories.
- Demo authentication through `DemoAuthRepository`.
- Account authentication through `RemoteAuthRepository` and Django JWT login.
- Session metadata stored in SharedPreferences.
- JWT tokens stored in `flutter_secure_storage`.
- Centralized Dio `ApiClient` with an access-token interceptor.
- Shared ApiClient provided to authenticated chat data sources.

### Chat

- `ChatRepository` contract.
- `DriftChatRepository` for Demo users.
- `RemoteChatDataSource` and `RemoteChatRepository` for Account users.
- Repository selection based on the authenticated user's mode.
- String conversation IDs in the domain; local Drift integer IDs are converted at the repository boundary, while remote IDs are UUID strings.
- Remote conversation list retrieval.
- Remote message retrieval and user-message creation.
- `USER` and `ASSISTANT` role mapping for visible message bubbles.
- `SYSTEM` messages filtered from the normal chat display.
- New Chat action in the current chat app bar; remote new-conversation behavior still needs explicit verification.

### Other application areas

- GoRouter navigation and Material 3 theme.
- A2UI integration and native DoctorCard component.
- UI Playground.

## Current Limitations and Next Work

- Account conversation history UI and switching between conversations are not complete.
- Account single-conversation delete and clear-all flows are not complete in the UI.
- Remote new-conversation creation and persistence after a full browser reload need explicit verification.
- The client does not automatically refresh expired access tokens yet.
- No local/remote synchronization or offline conflict policy is implemented.
- No automatic assistant response generation exists. A message with role `ASSISTANT` is displayed as an assistant response, but the role does not invoke AI.
- Registration and password-reset flows are not implemented in the Flutter client.
- Doctor discovery, appointments, and patient profile workflows are not implemented.
- Production deployment, security, privacy, and healthcare compliance work is deferred.

## Verification Record

On 26 November 2026:
- `flutter analyze` completed with no issues after remote chat integration changes.
- `flutter test test/features/chat/presentation/cubit/chat_cubit_test.dart` passed 5 tests.
- Account login from Chrome and authenticated conversation/message requests were manually verified against Django.
- Django logged a successful message creation response (`201 Created`) followed by message retrieval.

The focused five-test result is not a claim that every Flutter test suite has been executed in this verification pass. The Django request log is manual integration evidence, not automated end-to-end coverage.

## Project Structure

```text
lib/
├── app/
│   ├── app.dart
│   └── router.dart
├── core/
│   ├── a2ui/
│   ├── config/
│   ├── database/
│   ├── network/
│   ├── storage/
│   └── theme/
└── features/
    ├── auth/
    │   ├── data/
    │   │   ├── datasources/
    │   │   └── repositories/
    │   ├── domain/
    │   └── presentation/
    ├── chat/
    │   ├── data/
    │   │   ├── datasources/
    │   │   └── repositories/
    │   ├── domain/
    │   ├── models/
    │   └── presentation/
    └── playground/
```

## Related Documentation

- [Project Overview](../PROJECT_OVERVIEW.md)
- [Backend Architecture](../backends/ARCHITECTURE.md)
- [Django Backend Guide](../backends/django_chat/README.md)
- [Architecture](../ARCHITECTURE.md)
- [Development Roadmap](../DEVELOPMENT_ROADMAP.md)
- [UI Guidelines](../UI_GUIDELINES.md)
- [Widgetbook Guide](../WIDGETBOOK.md)
