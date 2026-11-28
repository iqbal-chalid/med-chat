# MedChat

MedChat is a conversational application platform with a Flutter client and a replaceable, provider-neutral backend boundary. The current implementation provides Demo and Account chat modes, account-scoped conversations, basic AI text responses, and a growing set of platform architecture specifications.

This repository is the main entry point for the project. Start here, then use the documentation index to find the relevant implementation guide or specification.

## Repository structure

```text
med-chat/
├── README.md
├── docs/
│   ├── README.md
│   ├── PROJECT_OVERVIEW.md
│   ├── DEVELOPMENT_ROADMAP.md
│   ├── ARCHITECTURE.md
│   ├── med_chat/
│   ├── backends/
│   │   └── django_chat/
│   ├── platform/
│   └── performance/
├── med_chat/                 # Flutter application and separate Widgetbook app
└── backends/
    └── django_chat/          # Current Django + DRF backend service
```

## Start here

1. Read the [Project Overview](docs/PROJECT_OVERVIEW.md) for scope and current implementation status.
2. Read the [Development Roadmap](docs/DEVELOPMENT_ROADMAP.md) for completed foundation and remaining work.
3. Use the [Documentation Index](docs/README.md) to navigate all project guides.

## Main implementation guides

- [Flutter Client](docs/med_chat/README.md) — setup, authentication, navigation, chat sessions, message behavior, and development checks.
- [Django Backend](docs/backends/django_chat/README.md) — setup, authentication, conversation/message APIs, responder integration, and backend verification.
- [Backend Services](docs/backends/README.md) — service boundaries and backend direction.
- [Backend Repository Architecture](docs/backends/ARCHITECTURE.md) — backend organization and provider-neutral boundaries.
- [Widgetbook Guide](docs/WIDGETBOOK.md) — reusable component development and inspection.

## Platform specifications

The [Platform Specifications Index](docs/platform/README.md) links the platform architecture documents. These describe intended contracts and future architecture; they must not be interpreted as proof that all corresponding capabilities are implemented.

## Development commands

Run Flutter commands from `med_chat/`:

```bash
flutter pub get
flutter analyze
flutter test
```

Run Django commands from `backends/django_chat/` after activating its virtual environment:

```bash
py manage.py check
py manage.py test apps.chat.tests
py manage.py runserver
```

See the component-specific guides for environment configuration, API URLs, migrations, and platform-specific setup.

## Documentation conventions

- The root `README.md` is the repository entry point.
- `docs/README.md` is the detailed documentation index.
- Project status is summarized in [Project Overview](docs/PROJECT_OVERVIEW.md) and [Development Roadmap](docs/DEVELOPMENT_ROADMAP.md).
- Clearly distinguish implemented behavior from proposed, deferred, or draft architecture.
