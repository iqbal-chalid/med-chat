# MedChat

MedChat is an AI-powered healthcare assistant prototype built with Flutter. Its goal is to provide a conversational healthcare experience where users can interact with an assistant and explore relevant interactive experiences directly within the conversation.

The project also explores **A2UI (Agent-to-User Interface)** for dynamically presenting interactive UI components in response to conversational context.

> **Project status:** Early development / prototype. The Flutter application foundation, chat UI, Cubit state management, local database foundation, A2UI integration, UI playground, and separate Widgetbook development app are implemented. AI integration, backend services, and healthcare workflows are not yet implemented.

## Goals

- Provide a conversational interface for general healthcare assistance.
- Explore dynamically rendered interactive UI through A2UI.
- Let users discover doctors and explore appointment availability.
- Support appointment booking and appointment management.
- Keep AI conversation logic separate from healthcare business rules.
- Start with simulated clinic, doctor, and appointment data to avoid unnecessary backend complexity.

## Planned features

- AI-powered chat for general health information.
- Doctor discovery and doctor details.
- Appointment availability and booking.
- Appointment management.
- Patient profile.
- Local or remote AI model integration.

These are product goals; they should not be interpreted as completed functionality.

## Technology

- **Flutter / Dart** — application UI and client.
- **GoRouter** — application navigation.
- **flutter_bloc** — Cubit-based state management.
- **Drift** — local SQLite database.
- **SharedPreferences** — lightweight local preferences.
- **A2UI** — structured interactive UI rendering.
- **Widgetbook** — separate development app for previewing UI components.
- **shadcn_flutter** and **shadcn_flutter_material** — UI component libraries and building blocks.
- **Gemma / on-device models** — planned local AI exploration.

## Current implementation status

### Implemented

- Flutter application initialized and running.
- GoRouter configured with `/` (ChatPage) and `/playground` (UI Playground).
- App-level `AppColors` and Material `AppTheme` created.
- Chat UI implemented:
  - Chat app bar.
  - Message list.
  - User and assistant message bubbles.
  - Message input.
  - New chat action.
- `ChatMessage` model implemented.
- `ChatState` and `ChatCubit` implemented.
- ChatCubit unit tests added.
- Drift database foundation created:
  - Conversations table.
  - Messages table.
  - Conversation-to-message relationship with cascade deletion.
- SharedPreferences service created for application preferences.
- A2UI packages integrated and smoke-tested.
- Native `DoctorCard` component implemented with widget tests.
- Separate Flutter Widgetbook application created.
- Widgetbook configured with MedChat's local path dependency.
- Widgetbook configured with viewport and Material theme addons.
- A2UI demos created for Text, Button, and Card.
- DoctorCard demonstrated in Widgetbook.
- Widgetbook uses manual component and use-case registration.
- Flutter analysis and existing automated tests pass.

### Not implemented yet

- Actual AI or Gemma integration.
- AI-generated assistant responses.
- Chat persistence through Drift.
- Chat repository and data layer.
- Conversation history management.
- A complete dynamic A2UI response workflow connected to the AI.
- Doctor discovery workflow.
- Appointment availability and booking.
- Appointment management.
- Patient profile.
- Production backend, authentication, or clinical data integrations.
- Production-grade privacy and security implementation.

## Getting started

### Requirements

- Flutter SDK compatible with the Dart SDK constraint in the relevant `pubspec.yaml`.
- A supported development environment.
- An emulator, physical device, or browser.

### Main application

From the `med_chat/` directory:

```bash
flutter pub get
flutter run
```

### Widgetbook

Widgetbook is a separate Flutter application inside the main Flutter project.

From the `med_chat/widgetbook/` directory:

```bash
flutter pub get
flutter run
```

### Navigation

Current application routes:

| Route         | Page          |
| ------------- | ------------- |
| `/`           | ChatPage      |
| `/playground` | UI Playground |

The UI Playground can currently be opened from the temporary navigation button on ChatPage.

## Project structure

High-level repository structure:

```text
med-chat/
├── README.md
└── med_chat/
    ├── lib/
    │   ├── app/
    │   ├── core/
    │   └── features/
    ├── test/
    ├── widgetbook/
    │   ├── lib/
    │   └── pubspec.yaml
    └── pubspec.yaml
```

The application follows a feature-first structure:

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

The structure may evolve as the application grows. Additional features such as doctors, appointments, and patient profiles will be introduced when their implementation begins.

## Development and testing

Run static analysis:

```bash
flutter analyze
```

Run all tests:

```bash
flutter test
```

Generate Drift database code when database definitions change:

```bash
dart run build_runner build --delete-conflicting-outputs
```

## Healthcare safety and scope

MedChat is a prototype, not a medical device or clinical service. It is intended for general health information and workflow demonstrations only.

It must not present itself as a substitute for diagnosis, treatment, or advice from qualified healthcare professionals. Users should be directed to appropriate emergency services in emergencies.

Patient information should be treated as sensitive. Avoid using real patient data in the prototype, and do not introduce production patient-data handling without an appropriate privacy and security design.

## License

No license has been specified yet.
