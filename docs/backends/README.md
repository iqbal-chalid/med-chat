# Backend Services

The `backends/` directory contains server-side services for MedChat. The current and only service is `django_chat/`, implemented with Django and Django REST Framework.

## Architectural responsibility

The backend is intended to become the application engine for the universal, server-driven conversational platform. It owns business rules, authorization, validation, persistence, and—when implemented—actions, workflow state, application configuration, and server-generated UI descriptions.

Account chat now follows an NLU-first route: a rule-based engine and conversation coordinator handle recognized deterministic intents before invoking the configured responder. The responder remains behind a provider abstraction and returns plain assistant text. Recognized doctor-availability requests can use extracted parameters and the Django healthcare availability service; the service, not the model, is authoritative for schedule data. The general structured AI response contract and action/workflow orchestration are not implemented.

## Current service

- `django_chat/`: Django project with `apps.accounts`, `apps.chat`, `apps.healthcare`, and `apps.configuration`; chat includes `nlu/` and `coordination/` packages.
- Authentication: Django built-in User credentials mapped to application Account/AuthIdentity records; JWT via SimpleJWT.
- Chat: account-scoped Conversation and Message APIs.
- Deterministic conversation handling: `NLUEngine` plus `ConversationCoordinator` for greetings, selected date/time requests, and a subset of doctor-availability requests.
- AI fallback: `BaseResponder`, `SimpleResponder`, and `GemmaResponder`.
- Local inference: Gemma 4 E2B through the LiteRT-LM OpenAI-compatible chat-completions API.
- Healthcare: facility, department, doctor, assignment, specialty, schedule, and appointment models; seeded demonstration data and a doctor-availability service.

## Planned backend capabilities

These remain architectural goals or incomplete capabilities:

- General action/capability registry and secure executor.
- Workflow definitions, instances, and state transitions.
- Provider-neutral structured AI response contract and orchestration.
- General-purpose server-driven UI descriptions and GENUI protocol beyond the first booking workflow.
- Complete server-driven branding/theme configuration, versioning, caching, and publication lifecycle (a limited settings/localized-content endpoint is now implemented).
- Production appointment booking hardening, detail/rescheduling, and PostgreSQL concurrency validation.

## Directory convention

Backend service directories use `{technology}_{service}` naming, currently `django_chat/`. Keep client-facing contracts provider-neutral where practical. Django is the current implementation, not a required permanent dependency for Flutter.

See [Backend Architecture](ARCHITECTURE.md), [Django Chat Guide](django_chat/README.md), [Healthcare Domain Guide](django_chat/HEALTHCARE.md), and [Conversation Coordination and NLU](django_chat/CONVERSATION_COORDINATION.md).


## Flutter chat integration checkpoint (8 December 2026)

The Flutter client now preserves local-first Drift persistence while using the existing Django Chat API for authenticated online exchanges. See the [Flutter Client Guide](../med_chat/README.md#local-first-online-chat-flow-8-december-2026) for the client repository composition and [Django Chat Backend Guide](django_chat/README.md#8-december-2026--flutter-local-first-client-integration) for the unchanged backend request lifecycle.


## Application configuration checkpoint (9 December 2026)

The current Django service includes a limited configuration endpoint at `GET /api/configuration/`. It returns global `AppSetting` values and language-specific `LocalizedContent`, including the localized chat welcome message. This endpoint is used by Flutter after login to obtain the welcome text matching the saved language preference. It should not be confused with the broader planned configuration service for published themes, branding, versioning, and client-side caching.

## Conversation context manager implementation (17 December 2026)

`ConversationContextManager` is implemented for the current doctor-availability and pharmacy-hours task families. It handles supported follow-up retention, entity updates, task switching, explicit reset detection, timestamps/expiration, and entity provenance. It is not a general Action/Workflow engine; broader task schemas and lifecycle policies remain future work. Doctor availability supports calendar-week and calendar-month date ranges. Facility discovery remains a separate unimplemented feature. See [Conversation Context Manager](../CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md) and [Conversation Coordination](django_chat/CONVERSATION_COORDINATION.md).

## Web Admin API bridge

The Django backend also hosts `web_admin_api/`, a centralized API integration layer for the React web Admin. It provides metadata, staff authentication, permission-checked model operations, and registered custom-form submissions. Domain models and business logic remain in their owning Django apps. See [Web Admin API](../../backends/django_chat/web_admin_api/README.md) and [Web Admin Architecture](../WEB_ADMIN_ARCHITECTURE.md).
