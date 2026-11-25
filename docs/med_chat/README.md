# MedChat Flutter App

This directory contains the main Flutter application for **MedChat**, an AI-powered healthcare assistant prototype.

The current application includes demo authentication, local chat persistence using Drift, a chat UI managed with Cubit, A2UI component exploration, and a separate Widgetbook project. The repository also contains a Django REST Framework backend under `backends/django_chat/`; the Flutter app is not connected to it yet.

## Requirements

- Flutter SDK compatible with the project's `pubspec.yaml`.
- Dart SDK compatible with the project's `pubspec.yaml`.

Check the `environment` section in `pubspec.yaml` for the exact Dart SDK constraint.

## Getting Started

From this directory:

```bash
flutter pub get
flutter run
```

List available devices:

```bash
flutter devices
```

Run on a specific device:

```bash
flutter run -d <device_id>
```

## Development Commands

Analyze the application:

```bash
flutter analyze
```

Run automated tests:

```bash
flutter test
```

Regenerate Drift code after changing database tables or schema definitions:

```bash
dart run build_runner build --delete-conflicting-outputs
```

## Current Implementation

- GoRouter navigation and Material 3 application theme.
- Login UI with Demo and Account mode selection.
- Demo authentication through `AuthCubit` and `DemoAuthRepository`.
- Session persistence and restoration using SharedPreferences.
- Logout and session clearing.
- Chat state management using `flutter_bloc` / Cubit.
- `ChatRepository` and `DriftChatRepository`.
- Local conversation and message storage using Drift.
- User-scoped conversation queries.
- New Chat and demo data reset operations.
- A2UI integration and native DoctorCard component.
- UI Playground.

## Current Limitations

- Account mode is a UI placeholder; remote authentication is not implemented.
- The chat does not generate AI responses.
- Remote conversation storage and synchronization are not implemented in the Flutter app. The separate Django backend has Conversation and Message CRUD APIs, but the client does not call them yet.
- Local user ID filtering is not a production security boundary.
- Doctor discovery, appointments, and patient profile workflows are not implemented.
- The demo reset interaction has an observed empty-chat behavior that was deferred for later investigation.

The developer reported on 25 November 2026 that `flutter analyze` found no issues and all 16 tests passed.

## Project Structure

```text
lib/
├── app/
│   ├── app.dart
│   └── router.dart
├── core/
│   ├── a2ui/
│   ├── database/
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

## Related Documentation

From this directory, the project documentation is available at:

- [Project Overview](../PROJECT_OVERVIEW.md)
- [Backend Architecture](../backends/ARCHITECTURE.md)
- [Django Backend Guide](../backends/django_chat/README.md)
- [Architecture](../ARCHITECTURE.md)
- [Development Roadmap](../DEVELOPMENT_ROADMAP.md)
- [UI Guidelines](../UI_GUIDELINES.md)
- [Widgetbook Guide](../WIDGETBOOK.md)

## Disclaimer

MedChat is a prototype for development and experimentation. It is not a medical device and does not provide professional medical diagnosis or treatment advice.
