# Backend Services

The `backends/` directory contains server-side services for MedChat. The current service is `django_chat/`, implemented with Django and Django REST Framework.

## Architectural responsibility

The backend is intended to become the application engine for the universal, server-driven conversational platform. It owns business rules, actions, workflow state, authorization, validation, persistence, application configuration, theme definitions, and server-generated UI descriptions.

Basic text response generation is integrated behind a responder abstraction. Django assembles recent conversation messages, calls the configured responder, and stores the returned assistant text. The current responder contract returns plain text; the future structured AI response contract and action/workflow orchestration are not implemented. Flutter does not call the model service directly.

## Current service

- `django_chat/`: Django project with `apps.accounts` and `apps.chat`.
- Authentication: Django built-in User credentials mapped to application Account/AuthIdentity records; JWT via SimpleJWT.
- Chat: account-scoped Conversation and Message APIs.
- AI response generation: `BaseResponder`, `SimpleResponder`, and `GemmaResponder`.
- Default provider: `AI_PROVIDER` defaults to `gemma`; it can be set to `simple` for a fixed development/test response.
- Local inference: `GemmaResponder` calls the LiteRT-LM OpenAI-compatible chat-completions API.

## Planned backend capabilities

These are architectural goals, not current implemented modules:

- Action/capability registry and executor.
- Workflow definitions and workflow instances/state.
- Provider-neutral AI orchestration and response normalization.
- Server-driven UI descriptions and GENUI protocol.
- App branding/theme/configuration endpoints.
- Business-domain modules (healthcare initially; other domains possible).

## Directory convention

Backend service directories use a technology/service naming convention, currently `django_chat/`. Keep cross-service API contracts and domain boundaries provider-neutral where practical.

See [Backend Architecture](ARCHITECTURE.md) and [Django Chat Guide](django_chat/README.md).


## Related documentation

- [Backend Repository Architecture](ARCHITECTURE.md)
- [Django Chat Backend Guide](django_chat/README.md)
- [Project Overview](../PROJECT_OVERVIEW.md)
- [Development Roadmap](../DEVELOPMENT_ROADMAP.md)
