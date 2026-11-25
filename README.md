# MedChat

**MedChat** is an AI-powered healthcare assistant prototype built with Flutter. It explores a chat-first healthcare experience, combining conversational AI with structured and interactive UI through A2UI (Agent-to-UI).

The project is being developed incrementally. The current milestone establishes demo authentication, locally persisted conversations and messages, and the application foundation needed before remote backend and AI integration.

## Current Development Status

### Implemented

- Flutter application foundation and Material 3 theme.
- Navigation using GoRouter.
- Login screen with explicit Demo and Account mode selection.
- Demo authentication using `AuthCubit` and `DemoAuthRepository`.
- Local demo-session persistence using SharedPreferences.
- Logout and session restoration.
- Chat state management using Cubit and `flutter_bloc`.
- Chat repository abstraction and Drift-backed implementation.
- Local conversation and message persistence using Drift.
- Conversation ownership field (`userId`) and user-scoped conversation queries.
- New conversation creation and message loading.
- Demo data initialization and reset operation.
- Drift Web configuration using `sqlite3.wasm` and `drift_worker.js`.
- A2UI integration and component exploration.
- Native `DoctorCard` component.
- Separate Widgetbook application for component development.
- A2UI Text, Button, and Card demonstrations.

### Not yet implemented

- Remote account authentication. The Account option is a UI placeholder and is not connected to a backend.
- AI response generation. The chat currently persists user messages and uses seeded sample messages; it is not yet connected to an AI service.
- Remote conversation storage or multi-device synchronization.
- Complete AI-driven A2UI rendering in the chat flow.
- Doctor discovery, appointment workflows, and patient profile services.
- Production-grade security, privacy, and healthcare compliance controls.

**Current verification:** the developer reported that `flutter analyze` completed with no issues and `flutter test` passed all 16 tests on 25 November 2026.

## Technology Stack

| Area | Technology |
|---|---|
| Application | Flutter, Dart |
| State management | `flutter_bloc` / Cubit |
| Navigation | GoRouter |
| UI | Material 3, `shadcn_flutter` |
| Local database | Drift / SQLite |
| Lightweight local storage | SharedPreferences |
| Dynamic UI exploration | A2UI |
| Component development | Widgetbook |

## Repository Structure

```text
med-chat/
├── docs/
│   ├── ARCHITECTURE.md
│   ├── DEVELOPMENT_ROADMAP.md
│   ├── PROJECT_OVERVIEW.md
│   ├── UI_GUIDELINES.md
│   ├── WIDGETBOOK.md
│   └── med_chat/
│       ├── README.md
│       └── widgetbook/
│           └── README.md
├── med_chat/
│   ├── lib/
│   ├── test/
│   └── widgetbook/
└── README.md
```

## Getting Started

Run the main application:

```bash
cd med_chat
flutter pub get
flutter run
```

Run static analysis and tests:

```bash
flutter analyze
flutter test
```

Generate Drift code after changing database tables or schema definitions:

```bash
dart run build_runner build --delete-conflicting-outputs
```

Run Widgetbook:

```bash
cd med_chat/widgetbook
flutter pub get
flutter run
```

For Flutter Web, the application uses the Drift web assets configured in `AppDatabase`: `sqlite3.wasm` and `drift_worker.js`. Keep the configured asset names aligned with the files served from the web directory.

## Documentation

| Document | Description |
|---|---|
| [Project Overview](docs/PROJECT_OVERVIEW.md) | Product vision, scope, current capabilities, and limitations. |
| [Architecture](docs/ARCHITECTURE.md) | Feature structure, authentication, chat state, repositories, and local persistence. |
| [Development Roadmap](docs/DEVELOPMENT_ROADMAP.md) | Completed milestones and upcoming implementation work. |
| [UI Guidelines](docs/UI_GUIDELINES.md) | Visual design and component conventions. |
| [Widgetbook Guide](docs/WIDGETBOOK.md) | Widgetbook setup and component catalog workflow. |
| [Main Flutter App Guide](docs/med_chat/README.md) | Commands and implementation notes for the Flutter app. |
| [Widgetbook App Guide](docs/med_chat/widgetbook/README.md) | Commands and use-case registration for Widgetbook. |

## Development Principles

- Build incrementally and keep the application runnable.
- Separate presentation, state management, and data access.
- Prefer Cubit for straightforward feature state management.
- Use repositories to isolate feature state from persistence details.
- Use Drift for structured relational data and SharedPreferences for lightweight preferences.
- Keep AI integration independent of healthcare business rules.
- Test meaningful behavior and verify changes with analysis and tests.
- Treat healthcare-related information as sensitive.

## Healthcare Disclaimer

MedChat is a development prototype, not a medical device or a substitute for professional medical advice, diagnosis, or treatment. It must not present AI-generated information as a definitive diagnosis. Any future production implementation requires appropriate clinical safety, privacy, security, and regulatory review.
