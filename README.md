# MedChat

MedChat is an offline-first conversational application platform built around a Flutter client and replaceable backend/AI-provider boundaries. The current implementation includes local Demo chat, authenticated Account chat, Django REST APIs, deterministic NLU handling with AI fallback, modular prompt assembly for Gemma, local Gemma inference through LiteRT-LM, and a healthcare domain foundation for doctor and schedule availability.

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
## Latest development checkpoint (8 December 2026)

The current NLU development iteration includes a five-class scikit-learn intent classifier, runtime enum alignment for `AI_REQUIRED` and `OUT_OF_CONTEXT`, a recorded 50/50 (100.00%) evaluation result on the fixed 50-example evaluation set, and successful physical-phone chat testing against the Django development backend. The evaluation result is dataset-specific and should not be interpreted as perfect generalization. Development console logs now distinguish incoming questions, NLU replies, AI/Gemma replies, and errors with color-coded output. See `docs/backends/django_chat/nlu/ml/README.md` and `docs/platform/ERROR_HANDLING_AND_OBSERVABILITY_SPECIFICATION.md`.
