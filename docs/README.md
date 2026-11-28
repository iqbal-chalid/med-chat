# MedChat Documentation

This is the documentation index for the entire MedChat repository. The repository-level [README](../README.md) is the project entry point; this page organizes the detailed guides, implementation records, and platform specifications.

## Project orientation

- [Project Overview](PROJECT_OVERVIEW.md) — vision, scope, responsibility boundaries, current implementation, and non-goals.
- [Development Roadmap](DEVELOPMENT_ROADMAP.md) — completed foundation, current design stage, later implementation phases, and known follow-ups.
- [Backend Application Architecture](ARCHITECTURE.md) — backend responsibilities, current Django service behavior, and target application-engine design.
- [UI and GENUI Guidelines](UI_GUIDELINES.md) — interaction principles, component design, server-driven UI constraints, and current UI implementation.
- [Widgetbook Guide](WIDGETBOOK.md) — component catalog development and inspection.

## Flutter client

- [Flutter Client Guide](med_chat/README.md) — setup, authentication, navigation, multi-session chat behavior, message-level AI errors, and current limitations.
- [Widgetbook Application README](med_chat/widgetbook/README.md) — the separate Widgetbook app's setup, use cases, and structure.

## Backend services

- [Backend Services Overview](backends/README.md) — service responsibilities and current/future backend capabilities.
- [Backend Repository Architecture](backends/ARCHITECTURE.md) — repository organization, naming convention, modular-monolith approach, identity, and API boundaries.
- [Django Chat Backend Guide](backends/django_chat/README.md) — setup, authentication, models, API endpoints, responder integration, and verification status.

## Platform architecture specifications

These documents describe intended platform contracts. They do not imply that every capability has been implemented. See the [Platform Specifications Index](platform/README.md) for platform architecture, application workflow, AI coordination, interaction protocol, GENUI, actions, workflow engine, application configuration, offline/synchronization, security/authentication, error handling/observability, and the extensibility draft.

## Performance records

- [Local LLM Performance Baseline](performance/medchat_local_llm_performance_baseline.md) — local LiteRT-LM measurements, experiments, observations, and optimization direction.

## Documentation conventions

- Treat **implemented/current** statements as descriptions of repository behavior at the recorded revision.
- Treat **planned/proposed/future/draft** statements as design intent, not delivered functionality.
- The [Project Overview](PROJECT_OVERVIEW.md) and [Development Roadmap](DEVELOPMENT_ROADMAP.md) are the primary sources for cross-project status.
- Component-specific setup belongs in the relevant application guide; platform-wide design belongs in `platform/`.
