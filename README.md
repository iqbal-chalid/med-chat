# MedChat

MedChat is an AI-powered healthcare assistant concept built with Flutter. Its goal is to let users have a natural conversation while the interface can present relevant interactive experiences—such as doctor discovery and appointment booking—directly within the conversation.

> **Project status:** Early development / prototype. The Flutter application foundation, UI playground, and separate Widgetbook development app are in place. AI integration, GenUI rendering, reusable component catalog, and healthcare workflows are planned, not yet implemented.

## Goals

- Provide a conversational interface for general healthcare assistance.
- Explore dynamically rendered interactive UI (GenUI) within a chat experience.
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

These are product goals; they should not be interpreted as completed functionality.

## Technology

- **Flutter / Dart** — application UI and client.
- **GoRouter** — application navigation.
- **shadcn_flutter** and **shadcn_flutter_material** — UI component libraries and building blocks.
- **Widgetbook** — separate development app for previewing and testing reusable widgets.
- **Gemma 4 / smaller on-device models** — planned local AI exploration.
- **GenUI** — planned approach for presenting interactive UI from conversation context.

See [UI Guidelines](docs/UI_GUIDELINES.md), [Architecture](docs/ARCHITECTURE.md), and [Widgetbook](docs/WIDGETBOOK.md).

## Current implementation status

Implemented or created so far:

- Flutter project initialized and running in Chrome.
- `go_router` configured with `/` (ChatPage) and `/playground` (UI Playground).
- App-level `AppColors` and Material `AppTheme` created.
- `shadcn_flutter` and `shadcn_flutter_material` dependencies added.
- UI Playground page created to explore components.
- Navigation from ChatPage to the UI Playground verified using `context.go('/playground')`.
- Separate Flutter application created under `widgetbook/`.
- Widgetbook configured to use MedChat as a local path dependency (`med_chat: path: ../`).
- Widgetbook `ViewportAddon` configured with iOS and Android device presets for responsive previews.
- Widgetbook `MaterialThemeAddon` configured with MedChat's `AppTheme.light`.
- `flutter analyze` in the Widgetbook project completed successfully with no issues.

Not implemented yet:

- AI or Gemma integration.
- GenUI renderer and dynamic UI protocol.
- Reusable MedChat component catalog (for example, AppButton, AppTextField, and AppCard).
- Doctor discovery workflow.
- Appointment booking and management workflows.
- Patient profile workflow.
- Production backend, authentication, or clinical data integrations.
- Dedicated shadcn_flutter theme integration in Widgetbook; the current theme addon configures Flutter Material `ThemeData`.

See [Development Roadmap](docs/DEVELOPMENT_ROADMAP.md) for the planned sequence and [Widgetbook](docs/WIDGETBOOK.md) for its setup.

## Getting started

### Requirements

- Flutter SDK compatible with the Dart SDK constraint in the relevant `pubspec.yaml`.
- A supported development environment.
- Chrome, if running the Flutter Web target.

### Main application

From the repository root:

```bash
flutter pub get
flutter run -d chrome
```

### Widgetbook

Widgetbook is a separate Flutter application inside this repository. From its directory:

```bash
cd widgetbook
flutter pub get
dart run build_runner build -d
flutter run -d chrome
```


See [Widgetbook Setup](docs/WIDGETBOOK.md) for details.

### Navigation

Current application routes:

| Route | Page |
|---|---|
| `/` | ChatPage |
| `/playground` | UI Playground |

The UI Playground can currently be opened from the temporary navigation button on ChatPage.

Flutter Web's default URL strategy uses a hash fragment. Therefore, a direct browser URL may look like:

```text
http://localhost:<port>/#/playground
```

The project has verified that this hash-based URL opens the playground. If adopting clean path URLs such as `/playground`, configure path URL strategy and ensure the production web server rewrites application routes to `index.html`.

## Project structure

Current high-level repository structure:

```text
med_chat/
├── lib/                  # Main MedChat Flutter application
├── docs/                 # Project and development documentation
├── widgetbook/           # Separate Widgetbook Flutter application
│   ├── lib/
│   └── pubspec.yaml
└── pubspec.yaml
```

The intended application structure is feature-first:

```text
lib/
├── app/
│   ├── app.dart
│   ├── router.dart
│   └── di/
├── core/
│   ├── ai/
│   ├── genui/
│   ├── theme/
│   ├── widgets/
│   ├── utils/
│   └── errors/
└── features/
    ├── chat/
    ├── doctors/
    ├── appointments/
    └── patient/
```

Each feature is intended to be organized into `data/`, `domain/`, and `presentation/` layers as appropriate. The structure is a target architecture and may evolve as implementation proceeds.

## Documentation

- [Project Overview](docs/PROJECT_OVERVIEW.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Development Roadmap](docs/DEVELOPMENT_ROADMAP.md)
- [UI Guidelines](docs/UI_GUIDELINES.md)
- [Widgetbook Setup](docs/WIDGETBOOK.md)

## Healthcare safety and scope

MedChat is a prototype, not a medical device or clinical service. It is intended for general health information and workflow demonstrations only. It must not present itself as a substitute for diagnosis, treatment, or advice from qualified healthcare professionals, and it must direct users to emergency services for emergencies.

Patient information should be treated as sensitive. Avoid using real patient data in the prototype, and do not add production patient-data handling without an appropriate privacy and security design.

## License

No license has been specified yet.
