# MedChat

**MedChat** is an AI-powered healthcare assistant prototype built with Flutter. It explores a chat-first healthcare experience, combining conversational AI with structured and interactive UI through A2UI (Agent-to-UI).

The repository now contains a Flutter frontend and its first backend service, a Django REST Framework application. The backend currently provides Conversation and Message CRUD APIs. Authentication, authorization, AI integration, and Flutter-to-backend integration remain future work.

## Current Development Status

### Flutter application

- Flutter application foundation and Material 3 theme.
- Navigation using GoRouter.
- Demo authentication using `AuthCubit` and `DemoAuthRepository`.
- Local demo-session persistence and restoration using SharedPreferences.
- Chat state management using Cubit and `flutter_bloc`.
- Chat repository abstraction and Drift-backed local persistence.
- Local conversation and message persistence, with local user-scoped conversation queries.
- A2UI integration and component exploration.
- Native `DoctorCard` component.
- Separate Widgetbook application for component development.

### Django backend

- Backend service organized under `backends/django_chat/`.
- Django project package named `config` and application code under `apps/chat/`.
- Django REST Framework configured.
- `Conversation` and `Message` models with UUID primary keys.
- Serializers and CRUD API views for conversations and messages.
- Conversation-to-message foreign-key relationship with cascade deletion.
- Conversation and Message CRUD operations manually tested using `curl`.

### Not yet implemented

- Remote account authentication and server-side authorization.
- User ownership enforcement for conversation and message API requests.
- Automated Django API tests.
- Flutter integration with the Django API and remote/local synchronization.
- AI response generation and AI service integration.
- End-to-end AI-driven A2UI rendering in the chat flow.
- Doctor discovery, appointment workflows, and patient profile services.
- Production-grade security, privacy, and healthcare compliance controls.

**Flutter verification:** the developer reported that `flutter analyze` completed with no issues and `flutter test` passed all 16 tests on 25 November 2026. This is a reported Flutter result; it is not a Django test result.

**Backend verification:** Conversation and Message CRUD endpoints were manually exercised with `curl` during the 25 November 2026 development session. Automated backend test coverage has not yet been added.

## Technology Stack

| Area | Technology | Responsibility |
|---|---|---|
| Frontend | Flutter, Dart | Cross-platform application |
| State management | `flutter_bloc` / Cubit | Feature state |
| Navigation | GoRouter | App navigation |
| UI | Material 3, `shadcn_flutter` | Application interface |
| Local database | Drift / SQLite | Local conversations and messages |
| Lightweight local storage | SharedPreferences | Demo session and preferences |
| Dynamic UI exploration | A2UI | Structured interactive UI |
| Component development | Widgetbook | Component catalog and visual inspection |
| Backend | Django, Django REST Framework | Conversation and Message APIs |
| Backend data models | Django ORM | Conversation and Message persistence |

The backend authentication provider, production database configuration, and AI provider have not yet been selected as implemented integrations.

## Repository Structure

```text
med-chat/
├── med_chat/                       # Flutter frontend
│   └── widgetbook/                 # Separate Widgetbook application
├── backends/
│   └── django_chat/                # Django + Django REST Framework backend
│       ├── config/                 # Django project configuration
│       ├── apps/
│       │   └── chat/               # Conversation and Message API
│       ├── requirements/           # Python dependency files
│       └── manage.py
├── docs/                           # Project and architecture documentation
├── tools/
├── backups/
└── README.md
```

Local-only files such as `.venv/`, database files, and environment files are not shown in this overview.

Documentation is organized separately from application source code:

```text
docs/
├── med_chat/                    # Flutter/mobile application documentation
│   └── widgetbook/              # Widgetbook-specific documentation
└── backends/                    # Backend documentation
    └── django_chat/             # Documentation for the Django chat service
```

The root `README.md` is the project entry point. General project documents remain directly under `docs/`; area-specific documentation lives under `docs/med_chat/` and `docs/backends/`.

## Getting Started

### Flutter application

```bash
cd med_chat
flutter pub get
flutter run
```

Run Flutter checks:

```bash
flutter analyze
flutter test
```

### Django backend

Open a terminal in `backends/django_chat/`, activate the backend virtual environment, and run the Django development server:

```cmd
python manage.py runserver
```

The API routes are mounted under `/api/`. See [Django Backend Guide](docs/backends/django_chat/README.md) for setup notes and endpoint details.

The exact dependency installation command should follow the requirement files present in `backends/django_chat/requirements/`.

### Widgetbook

```bash
cd med_chat/widgetbook
flutter pub get
flutter run
```

For Flutter Web, the application uses the Drift web assets configured in `AppDatabase`: `sqlite3.wasm` and `drift_worker.js`. Keep the configured asset names aligned with the files served from the web directory.

## API Overview

| Method | Endpoint | Purpose |
|---|---|---|
| GET, POST | `/api/conversations/` | List or create conversations |
| GET, PUT, PATCH, DELETE | `/api/conversations/{conversation_id}/` | Retrieve, update, or delete a conversation |
| GET, POST | `/api/conversations/{conversation_id}/messages/` | List or create messages in a conversation |
| GET, PUT, PATCH, DELETE | `/api/messages/{message_id}/` | Retrieve, update, or delete a message |

These endpoints are currently development APIs. They do not yet enforce authenticated user ownership and must not be exposed as a production patient-data API.

## Documentation

| Document | Description |
|---|---|
| [Project Overview](docs/PROJECT_OVERVIEW.md) | Product vision, scope, current capabilities, and limitations. |
| [Architecture](docs/ARCHITECTURE.md) | Flutter architecture, local persistence, and frontend/backend relationship. |
| [Backend Architecture](docs/backends/ARCHITECTURE.md) | Repository organization, backend service direction, and current backend boundaries. |
| [Development Roadmap](docs/DEVELOPMENT_ROADMAP.md) | Completed milestones and upcoming implementation work. |
| [UI Guidelines](docs/UI_GUIDELINES.md) | Visual design and component conventions. |
| [Widgetbook Guide](docs/WIDGETBOOK.md) | Widgetbook setup and component catalog workflow. |
| [Flutter App Guide](docs/med_chat/README.md) | Commands and implementation notes for the Flutter app. |
| [Backend Documentation Index](docs/backends/README.md) | Entry point for backend architecture and service documentation. |
| [Widgetbook App Guide](docs/med_chat/widgetbook/README.md) | Commands and use-case registration for Widgetbook. |
| [Django Backend Guide](docs/backends/django_chat/README.md) | Backend setup, models, endpoints, and current limitations. |

## Development Principles

- Build incrementally and keep each application runnable.
- Keep the Flutter frontend and backend service boundaries explicit.
- Start the Django backend as a modular monolith; do not split services prematurely.
- Separate presentation, state management, and data access.
- Prefer Cubit for straightforward Flutter feature state management.
- Use repositories to isolate feature state from persistence details.
- Do not trust client-supplied user IDs as proof of identity or ownership.
- Keep AI integration independent of healthcare business rules.
- Test meaningful behavior and distinguish manual checks from automated tests.
- Treat healthcare-related information as sensitive.

## Healthcare Disclaimer

MedChat is a development prototype, not a medical device or a substitute for professional medical advice, diagnosis, or treatment. It must not present AI-generated information as a definitive diagnosis. Any future production implementation requires appropriate clinical safety, privacy, security, access-control, and regulatory review.
