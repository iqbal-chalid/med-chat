# MedChat Flutter App

This directory contains the main Flutter application for **MedChat**, an AI-powered healthcare assistant prototype.

The application provides a chat-first interface designed to support future healthcare workflows, including AI-assisted conversations, doctor discovery, and appointment management.

## Requirements

- Flutter SDK 3.47.7 or compatible
- Dart SDK 3.13.5 or compatible

## Getting Started

From this directory, run:

```bash
flutter pub get
```

Start the application:

```bash
flutter run
```

To run on a specific device, first check available devices:

```bash
flutter devices
```

Then specify the target:

```bash
flutter run -d <device_id>
```

## Development

### Analyze the code

```bash
flutter analyze
```

### Run tests

```bash
flutter test
```

### Generate Drift database code

When modifying Drift tables or database definitions, run:

```bash
dart run build_runner build --delete-conflicting-outputs
```

## Current Implementation

The application currently includes:

- Chat interface with message bubbles and message input.
- Chat state management using `flutter_bloc` and Cubit.
- Conversation and message database tables using Drift.
- Local preferences using SharedPreferences.
- Navigation using GoRouter.
- Material 3 application theme.
- A2UI integration using `a2ui_core` and `a2ui_flutter`.
- A native DoctorCard component.
- UI playground for component experimentation.

**Note:** Chat messages are currently managed in memory. Drift database persistence has not yet been integrated into the chat workflow. AI response generation and real healthcare services are also not implemented yet.

## Project Structure

```text
lib/
├── app/
├── core/
│   ├── a2ui/
│   ├── database/
│   ├── storage/
│   └── theme/
└── features/
    └── chat/
        ├── models/
        └── presentation/
            ├── cubit/
            ├── pages/
            └── widgets/
```

## Related Documentation

For more information about the project, see:

- [Project Overview](../docs/PROJECT_OVERVIEW.md)
- [Architecture](../docs/ARCHITECTURE.md)
- [Development Roadmap](../docs/DEVELOPMENT_ROADMAP.md)
- [UI Guidelines](../docs/UI_GUIDELINES.md)
- [Widgetbook](../docs/WIDGETBOOK.md)

## Disclaimer

MedChat is a prototype for development and experimentation. It is not a medical device and does not provide professional medical diagnosis or treatment advice.
