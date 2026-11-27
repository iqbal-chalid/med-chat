# MedChat

MedChat is a conversational application platform prototype built around a reusable Flutter client and a replaceable backend. The long-term goal is to let backend capabilities, workflows, configuration, and declarative UI descriptions define business experiences while Flutter provides the shared application runtime.

The current repository contains a Flutter client, a Django REST Framework backend, local AI-provider integration, and exploratory A2UI/GENUI component work. The broader action/workflow orchestration and live server-driven UI architecture are documented as planned platform capabilities; they are not all implemented yet.

## Start here

| If you want to... | Read |
|---|---|
| Understand the product vision, scope, and implementation status | [Project Overview](docs/PROJECT_OVERVIEW.md) |
| Find any project document | [Documentation Index](docs/README.md) |
| Develop the Flutter application | [Flutter Client Guide](docs/med_chat/README.md) |
| Develop or inspect reusable UI components | [Widgetbook Guide](docs/WIDGETBOOK.md) |
| Understand the backend services and repository layout | [Backend Services](docs/backends/README.md) |
| Set up and work on the Django backend | [Django Chat Backend](docs/backends/django_chat/README.md) |
| Review the development sequence and next work | [Development Roadmap](docs/DEVELOPMENT_ROADMAP.md) |
| Understand the platform-level target architecture | [Platform Specifications](docs/platform/README.md) |

## Repository layout

```text
med-chat/
├── README.md
├── med_chat/                         # Flutter production application
│   └── widgetbook/                   # Separate Widgetbook Flutter application
├── backends/
│   └── django_chat/                  # Current Django + DRF backend
└── docs/
    ├── README.md                     # Documentation index
    ├── PROJECT_OVERVIEW.md
    ├── ARCHITECTURE.md               # Backend application responsibilities and target engine
    ├── DEVELOPMENT_ROADMAP.md
    ├── UI_GUIDELINES.md
    ├── WIDGETBOOK.md
    ├── med_chat/                     # Flutter-specific documentation
    ├── backends/                     # Backend repository and service documentation
    ├── platform/                     # Platform architecture specifications
    └── performance/                  # Local model performance records
```

## Current implementation at a glance

- **Flutter client:** Demo and Account authentication, Cubit-based state management, chat UI, local/remote chat repository abstraction, and four authenticated navigation destinations: Chat, Ongoing, Actions, and Profile.
- **Django backend:** Account identity mapping, JWT login/refresh, account-scoped conversation/message APIs, and a responder abstraction.
- **AI:** Django can use the local LiteRT-LM OpenAI-compatible endpoint through `GemmaResponder`; `SimpleResponder` remains available for development/testing. The provider is selected through `AI_PROVIDER`.
- **Local persistence and networking:** Drift, Dio, SharedPreferences, and secure token storage are used in the Flutter client.
- **Platform direction:** Action registry, workflow engine, provider-neutral structured AI response contract, server-driven app configuration, and live server-driven GENUI rendering remain future implementation work.

For verified details and limitations, use the [Project Overview](docs/PROJECT_OVERVIEW.md) and [Development Roadmap](docs/DEVELOPMENT_ROADMAP.md).

## Development entry points

Run commands from the relevant application directory.

### Flutter application

```powershell
cd med_chat
flutter pub get
flutter analyze
flutter test
flutter run
```

### Widgetbook

```powershell
cd med_chat/widgetbook
flutter pub get
flutter analyze
flutter test
flutter run
```

Widgetbook is a separate component-development and inspection application, not the production MedChat app. See the [Widgetbook Guide](docs/WIDGETBOOK.md).

### Django backend

Follow the environment setup in [Django Chat Backend](docs/backends/django_chat/README.md). The development server is started from `backends/django_chat/` after configuring its local environment.

## Important status note

The architecture documents distinguish implemented behavior from proposed design. A specification or roadmap item does not mean its API, database model, UI, or runtime capability already exists. Check the [Project Overview](docs/PROJECT_OVERVIEW.md), [Flutter Client Guide](docs/med_chat/README.md), and [Development Roadmap](docs/DEVELOPMENT_ROADMAP.md) for implementation status.
