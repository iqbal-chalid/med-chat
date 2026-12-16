# MedChat Platform Architecture Specifications

This directory contains the platform-level design decisions agreed during the 27 November 2026 architecture session. These documents describe the intended architecture; they do not imply that the corresponding capabilities are already implemented. The implementation status remains documented in the project overview and development roadmap.

## Documents

- [Architecture](ARCHITECTURE.md)
- [Application Workflow Model](APPLICATION_WORKFLOW_MODEL.md)
- [AI Coordination Model](AI_COORDINATION_MODEL.md)
- [Interaction Protocol](INTERACTION_PROTOCOL.md)
- [GENUI Specification](GENUI_SPECIFICATION.md)
- [Action System](ACTION_SYSTEM_SPECIFICATION.md)
- [Workflow Engine](WORKFLOW_ENGINE_SPECIFICATION.md)
- [Application Configuration](APPLICATION_CONFIGURATION_SPECIFICATION.md)
- [Offline and Synchronization](OFFLINE_AND_SYNCHRONIZATION_SPECIFICATION.md)
- [Security and Authentication](SECURITY_AND_AUTHENTICATION_SPECIFICATION.md)
- [Error Handling and Observability](ERROR_HANDLING_AND_OBSERVABILITY_SPECIFICATION.md)
- [Extensibility and Plugin Architecture](EXTENSIBILITY_AND_PLUGIN_ARCHITECTURE.md) — draft, not approved.

These specifications are conceptual contracts. Concrete API schemas, database models, endpoint definitions, and implementation interfaces are deferred until the relevant development phase. The current partial NLU-first implementation is recorded separately in the [Conversation Coordination and NLU Guide](../backends/django_chat/CONVERSATION_COORDINATION.md) and should not be mistaken for a complete Action/Workflow engine.


## Project context

- [Repository README](../../README.md)
- [Documentation Index](../README.md)
- [Project Overview](../PROJECT_OVERVIEW.md)
- [Development Roadmap](../DEVELOPMENT_ROADMAP.md)
- [Backend Application Architecture](../ARCHITECTURE.md)
- [UI and GENUI Guidelines](../UI_GUIDELINES.md)


## Implementation status note (9 December 2026)

A limited application-configuration endpoint is now implemented for global settings and localized text, including the Indonesian/English chat welcome message. The [Application Configuration Specification](APPLICATION_CONFIGURATION_SPECIFICATION.md) records this implemented slice separately from the broader target design for theme, branding, publication, versioning, and offline caching. Other platform specifications remain architectural guidance unless their implementation is explicitly recorded in the project overview or relevant implementation guide.

## Next planned phase: Conversation Context Manager

The next planned phase is to add a reusable backend context manager for task continuation, entity updates, topic switching, explicit reset, and context expiration. This is planned work, not implemented functionality. See [Conversation Context Manager Next Phase](../CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md) for the design, boundaries, examples, and acceptance tests.
