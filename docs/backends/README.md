# Backend Services

The `backends/` directory contains server-side services for MedChat. The current service is `django_chat/`, implemented with Django and Django REST Framework.

## Architectural responsibility

The backend is intended to become the application engine for the universal, server-driven conversational platform. It owns business rules, actions, workflow state, authorization, validation, persistence, application configuration, theme definitions, and server-generated UI descriptions.

AI is integrated behind a provider abstraction. The backend supplies context, interprets the provider's structured output, and controls application behavior. Flutter does not call the model service directly.

## Current service

- `django_chat/`: Django project with `apps.accounts` and `apps.chat`.
- Authentication: Django built-in User credentials mapped to application Account/AuthIdentity records; JWT via SimpleJWT.
- Chat: account-scoped Conversation and Message APIs.
- AI: `BaseResponder`, `SimpleResponder`, and `GemmaResponder`.
- Local inference: LiteRT-LM OpenAI-compatible API.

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
