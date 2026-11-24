# MedChat

**MedChat** is an AI-powered healthcare assistant prototype built with Flutter. It aims to provide a chat-first healthcare experience, combining AI-assisted conversations with interactive healthcare components and services.

The project explores the integration of conversational AI and dynamic UI rendering using A2UI (Agent-to-UI).

## Project Goals

MedChat aims to provide a unified healthcare experience through:

- **AI Healthcare Assistant** — Conversational assistance for healthcare-related questions.
- **Doctor Discovery** — Explore doctors and their professional information.
- **Appointment Management** — Check availability and manage appointments.
- **Interactive UI** — Display structured and interactive content within conversations.
- **Patient Experience** — Provide a convenient interface for future healthcare services.

## Current Development Status

The project is under active development.

### Implemented

- Flutter application foundation.
- Material 3 theme and application styling.
- Navigation using GoRouter.
- Chat interface with message input and message bubbles.
- Chat state management using Cubit and `flutter_bloc`.
- Local database foundation using Drift.
- Local preferences using SharedPreferences.
- A2UI integration using `a2ui_core` and `a2ui_flutter`.
- Native `DoctorCard` component.
- Widgetbook application for component development and visual inspection.
- A2UI demonstrations for Text, Button, and Card components.

### In Progress / Planned

- Chat repository and Drift persistence integration.
- AI model integration and real assistant responses.
- Dynamic A2UI rendering driven by AI responses.
- Doctor discovery and appointment workflows.
- Patient profile and healthcare services.
- Backend integration and authentication.
- Production readiness and security improvements.

**Important:** The current chat interface is a working UI prototype. AI response generation and persistent chat history are not yet integrated.

## Technology Stack

| Area                  | Technology           |
| --------------------- | -------------------- |
| Application           | Flutter, Dart        |
| State Management      | flutter_bloc (Cubit) |
| Navigation            | GoRouter             |
| UI                    | Material 3           |
| Dynamic UI            | A2UI                 |
| Local Database        | Drift, SQLite        |
| Local Preferences     | SharedPreferences    |
| Component Development | Widgetbook           |

AI model selection and backend technologies remain subject to future implementation decisions.

## Repository Structure

```text
med-chat/
├── docs/
│   ├── PROJECT_OVERVIEW.md
│   ├── ARCHITECTURE.md
│   ├── DEVELOPMENT_ROADMAP.md
│   ├── UI_GUIDELINES.md
│   └── WIDGETBOOK.md
│
├── med_chat/
│   ├── lib/
│   ├── test/
│   └── README.md
│
├── med_chat/widgetbook/
│   └── README.md
│
└── README.md
```

## Getting Started

The main Flutter application is located in `med_chat/`.

```bash
cd med_chat
flutter pub get
flutter run
```

To run the Widgetbook application:

```bash
cd med_chat/widgetbook
flutter pub get
flutter run
```

See the application-specific README files for more detailed instructions.

## Documentation

The `docs/` directory contains the project's technical and development documentation.

| Document                                           | Description                                                           |
| -------------------------------------------------- | --------------------------------------------------------------------- |
| [Project Overview](docs/PROJECT_OVERVIEW.md)       | Product vision, goals, scope, and features.                           |
| [Architecture](docs/ARCHITECTURE.md)               | Application structure, architectural decisions, and technical design. |
| [Development Roadmap](docs/DEVELOPMENT_ROADMAP.md) | Implementation milestones and planned development.                    |
| [UI Guidelines](docs/UI_GUIDELINES.md)             | UI design principles, styling, and component guidelines.              |
| [Widgetbook Guide](docs/WIDGETBOOK.md)             | Widgetbook setup, organization, and component demonstrations.         |

### Application Guides

- [Main Flutter Application](med_chat/README.md)
- [Widgetbook Application](med_chat/widgetbook/README.md)

## Development Principles

The project follows these principles:

- Build incrementally and keep the architecture maintainable.
- Separate application features from shared infrastructure.
- Use reusable Flutter components.
- Keep UI development independent from backend and AI integration where practical.
- Test important business logic and application behavior.
- Treat healthcare information responsibly.

## Healthcare Disclaimer

MedChat is a development prototype, not a medical device or a substitute for professional medical advice, diagnosis, or treatment.

Any future healthcare-related functionality must be designed with appropriate safety, privacy, and security considerations.
