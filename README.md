# MedChat

MedChat is an offline-first conversational application platform built around a Flutter client and replaceable backend/AI-provider boundaries. The current implementation includes authenticated chat, Drift-backed local persistence, a local-first chat coordinator that connects to Django REST APIs, deterministic NLU handling with AI fallback, modular prompt assembly for Gemma, local Gemma inference through LiteRT-LM, a healthcare domain foundation for doctor and schedule availability, and a Django-backed application configuration endpoint for localized welcome content.

This repository-level README is the main entry point. It describes the repository and points to the implementation guides and architecture specifications.

## Repository structure

```text
med-chat/
├── README.md
├── docs/
│   ├── README.md
│   ├── PROJECT_OVERVIEW.md
│   ├── DEVELOPMENT_ROADMAP.md
│   ├── med_chat/
│   ├── backends/
│   ├── platform/
│   └── performance/
├── med_chat/                 # Flutter application and separate Widgetbook app
└── backends/
    └── django_chat/          # Current Django + DRF backend
```

## Start here

1. Read [Project Overview](docs/PROJECT_OVERVIEW.md) for the product vision, current implementation, and limitations.
2. Read [Development Roadmap](docs/DEVELOPMENT_ROADMAP.md) for completed work and remaining tasks.
3. Use the [Documentation Index](docs/README.md) to navigate all guides and specifications.

## Implementation guides

- [Flutter Client](docs/med_chat/README.md) — setup, authentication, navigation, local/remote chat, and client behavior.
- [Django Backend](docs/backends/django_chat/README.md) — setup, authentication, chat APIs, AI responder, healthcare domain, and verification.
- [Healthcare Domain](docs/backends/django_chat/HEALTHCARE.md) — facilities, departments, doctors, specialties, schedules, appointments, availability, seed data, and current API scope.
- [Conversation Coordination and NLU](docs/backends/django_chat/CONVERSATION_COORDINATION.md) — deterministic intent routing, entity extraction, AI fallback, NLU coverage, and benchmark source labels.
- [Backend Services](docs/backends/README.md) — service boundaries and backend direction.
- [Backend Repository Architecture](docs/backends/ARCHITECTURE.md) — backend organization and provider-neutral boundaries.
- [Widgetbook Guide](docs/WIDGETBOOK.md) — reusable component development and inspection.
- [Local LLM Performance Baseline](docs/performance/medchat_local_llm_performance_baseline.md) — LiteRT-LM experiments, NLU-versus-AI routing measurements, and the application evaluation approach.

## Platform specifications

The [Platform Specifications Index](docs/platform/README.md) links the platform architecture documents. These describe intended contracts and future architecture; they must not be interpreted as proof that every corresponding capability is implemented.

## Development commands

Run Flutter commands from `med_chat/`:

```bash
flutter pub get
flutter analyze
flutter test
```

Run Django commands from `backends/django_chat/` after activating its virtual environment:

```bash
python manage.py check
python manage.py test
python manage.py runserver 0.0.0.0:8000
```

Seed the healthcare demonstration data with:

```bash
python manage.py seed_healthcare
```

The development-only AI response evaluation runner is separate from the regular Django test suite: it sends test cases through `ConversationCoordinator`, records NLU-versus-AI routing, and uses the configured application database so Healthcare availability cases can query the data injected by `seed_healthcare`. See the [Django Backend Guide](docs/backends/django_chat/README.md#ai-response-evaluation) and [Conversation Coordination Guide](docs/backends/django_chat/CONVERSATION_COORDINATION.md) for its database behavior, source indicators, validations, and performance metrics.

See the component-specific guides for environment configuration, API URLs, migrations, and platform-specific setup.

## Documentation conventions

- The root `README.md` is the repository entry point.
- `docs/README.md` is the detailed documentation index.
- [Project Overview](docs/PROJECT_OVERVIEW.md) and [Development Roadmap](docs/DEVELOPMENT_ROADMAP.md) are the primary cross-project status documents.
- Clearly distinguish implemented behavior from proposed, deferred, or draft architecture.
- Test results are point-in-time records; rerun the documented commands against the current checkout before release.

## Modular prompt configuration

The Django Gemma responder now assembles its final system prompt from nine Markdown modules using `apps.chat.prompt_builder.PromptBuilder`. See [Conversation Coordination and NLU](docs/backends/django_chat/CONVERSATION_COORDINATION.md#10-modular-prompt-assembly-4-december-2026) for the runtime flow and verification notes.
## Latest development checkpoint (12 December 2026)

The NLU iteration includes a five-class scikit-learn intent classifier, runtime enum alignment for `AI_REQUIRED` and `OUT_OF_CONTEXT`, and a recorded 50/50 (100.00%) result on the fixed 50-example evaluation set. This result is dataset-specific and is not a guarantee of generalization. Physical-device chat testing against the Django development backend was successful.

The authenticated Flutter chat path uses a local-first `ChatCoordinator`:

- `DriftChatRepository` persists conversations and messages locally.
- `RemoteChatRepository` communicates with Django through the shared `ApiClient` / Dio instance.
- `ChatCoordinator` writes the user message locally first, creates/maps the remote conversation when needed, submits it to Django, fetches the resulting conversation messages, and stores the assistant response in Drift.
- `ChatCubit` generates an RFC 4122 UUID v4 for each new user message. The UUID is persisted as `client_message_id` and reused for retries.
- Django enforces per-conversation idempotency, tracks `PROCESSING` / `COMPLETED` / `FAILED`, and prevents a repeated request from generating another assistant response when the original request is already complete.

The message-idempotency implementation has passed sequential replay, payload-conflict, failed-message retry, and duplicate-during-processing checks. The simultaneous first-submission case is deferred because the current SQLite test environment reports `database table is locked`; it will be revisited with PostgreSQL. See [Chat Message Idempotency](docs/CHAT_MESSAGE_IDEMPOTENCY.md) for the contract and verification record.

This is still not a complete synchronization system. Manual retry reuses the original UUID, but durable automatic retry scheduling, connectivity-triggered synchronization, remote deletion propagation, and complete remote-history reconciliation remain future work.

See [Flutter Client](docs/med_chat/README.md), [Project Overview](docs/PROJECT_OVERVIEW.md), [Chat Message Idempotency](docs/CHAT_MESSAGE_IDEMPOTENCY.md), [Conversation Coordination](docs/CONVERSATION_COORDINATION.md), and [Development Roadmap](docs/DEVELOPMENT_ROADMAP.md).


## 9 December 2026 — Application configuration and localized welcome

The Django `apps.configuration` app now provides a public, read-only configuration endpoint at `GET /api/configuration/?language={id|en}`. It returns application settings and localized content. `AppSetting` stores global application settings, while `LocalizedContent` stores language-specific text. The seeded `welcome_message` content is available in Indonesian (`id`) and English (`en`).

The Flutter client reads the saved language code from `PreferencesService` and requests the matching welcome message through `RemoteConfigurationDataSource`. `ChatCubit` displays the welcome as a temporary assistant-side UI message for a new/empty chat; it is not submitted to Django as a chat message, persisted in Drift, or sent to the AI responder. Existing conversations with messages do not receive the welcome again. If configuration retrieval fails or times out, chat continues without the welcome message.

This is a first configuration capability, not the complete server-driven configuration system. Theme/branding delivery, versioning, caching, administration UI, and a general configuration synchronization policy remain future work. See the [Application Configuration Specification](docs/platform/APPLICATION_CONFIGURATION_SPECIFICATION.md), [Flutter Client](docs/med_chat/README.md), and [Django Backend](docs/backends/django_chat/README.md).
