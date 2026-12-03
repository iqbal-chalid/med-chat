# MedChat Documentation

This is the documentation index for the MedChat repository. The repository-level [README](../README.md) is the project entry point; this page organizes implementation guides, records, and platform specifications.

## Project orientation

- [Project Overview](PROJECT_OVERVIEW.md) — vision, scope, current implementation, boundaries, and non-goals.
- [Development Roadmap](DEVELOPMENT_ROADMAP.md) — completed work, current stage, limitations, and next steps.
- [Backend Application Architecture](ARCHITECTURE.md) — backend responsibilities, current Django service, and target application-engine design.
- [UI and GENUI Guidelines](UI_GUIDELINES.md) — interaction principles, component design, and current UI exploration.
- [Widgetbook Guide](WIDGETBOOK.md) — reusable component catalog development and inspection.

## Flutter client

- [Flutter Client Guide](med_chat/README.md) — setup, authentication, navigation, local/remote chat behavior, and current limitations.
- [Widgetbook Application README](med_chat/widgetbook/README.md) — the separate Widgetbook app's setup and use cases.

## Backend services

- [Backend Services Overview](backends/README.md) — service responsibilities and current/future capabilities.
- [Backend Repository Architecture](backends/ARCHITECTURE.md) — repository organization, modular-monolith approach, identity, and API boundaries.
- [Django Chat Backend Guide](backends/django_chat/README.md) — setup, authentication, chat APIs, AI integration, and verification.
- [Healthcare Domain Guide](backends/django_chat/HEALTHCARE.md) — implemented healthcare models, specialty normalization, schedules, availability service, seed data, and booking limitations.
- [Conversation Coordination and NLU](backends/django_chat/CONVERSATION_COORDINATION.md) — the current deterministic NLU-first routing, entity extraction, AI fallback, known coverage gaps, and benchmark source indicators.

## Platform architecture specifications

These documents describe intended platform contracts. They do not imply that every capability has been implemented. See the [Platform Specifications Index](platform/README.md) for platform architecture, workflow, AI coordination, interaction protocol, GENUI, actions, application configuration, offline/synchronization, security/authentication, and error handling/observability. The extensibility document is a draft.

## Performance records

- [Local LLM Performance Baseline](performance/medchat_local_llm_performance_baseline.md) — recorded LiteRT-LM measurements, hardware context, NLU-versus-AI evaluation results, token usage, and optimization direction.

## Documentation conventions

- Treat implemented/current statements as descriptions of behavior at the documented revision.
- Treat planned/proposed/future/draft statements as design intent, not delivered functionality.
- The [Project Overview](PROJECT_OVERVIEW.md) and [Development Roadmap](DEVELOPMENT_ROADMAP.md) are the primary sources for cross-project status.
- Component-specific setup belongs in the relevant application guide; platform-wide design belongs in `platform/`.
