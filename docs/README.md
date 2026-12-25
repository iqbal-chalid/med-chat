# MedChat Documentation

This is the documentation index for the MedChat repository. The repository-level [README](../README.md) is the project entry point; this page organizes implementation guides, records, and platform specifications.

## Project orientation

- [Project Overview](PROJECT_OVERVIEW.md) — vision, scope, current implementation, boundaries, and non-goals.
- [Development Roadmap](DEVELOPMENT_ROADMAP.md) — completed work, current stage, limitations, and next steps.
- [Conversation Context Manager — Next Phase](CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md) — initial doctor/pharmacy context switching implementation, verified scenarios, and remaining lifecycle design.
- [Backend Application Architecture](ARCHITECTURE.md) — backend responsibilities, current Django service, and target application-engine design.
- [UI and GENUI Guidelines](UI_GUIDELINES.md) — interaction principles, component design, and current UI exploration.
- [Widgetbook Guide](WIDGETBOOK.md) — reusable component catalog development and inspection.
- [20 December UI Update](DEVELOPMENT_UPDATE_20261220_SPLASH_TRANSITION.md) — chat-first navigation, two-stage splash/authentication flow, and Developer Settings layout.

## Flutter client

- [Flutter Client Guide](med_chat/README.md) — setup, authentication, navigation, local/remote chat behavior, and current limitations.
- [Voice Input Implementation](speech/VOICE_INPUT_IMPLEMENTATION_20261218.md) — voice-mode transcript, live waveform, Discard/Submit behavior, language preference, and browser requirements.
- [Speech Cross-Platform Test Plan](speech/CROSS_PLATFORM_TEST_PLAN.md) — manual Chrome and physical-device verification scenarios.
- [Widgetbook Application README](med_chat/widgetbook/README.md) — the separate Widgetbook app's setup and use cases.

## Backend services

- [Backend Services Overview](backends/README.md) — service responsibilities and current/future capabilities.
- [Backend Repository Architecture](backends/ARCHITECTURE.md) — repository organization, modular-monolith approach, identity, and API boundaries.
- [Django Chat Backend Guide](backends/django_chat/README.md) — setup, authentication, chat APIs, AI integration, application configuration, and verification.
- [Healthcare Domain Guide](backends/django_chat/HEALTHCARE.md) — healthcare models, schedules, availability, appointment APIs, conversational booking/cancellation integration, pharmacy-hours MVP, seed data, and remaining hardening.
- [Pharmacy Data Setup](backends/django_chat/PHARMACY_DATA_SETUP.md) — pharmacy directory configuration, demo seeding, weekly-hours format, limitations, and focused tests.
- [Conversation Coordination and NLU](backends/django_chat/CONVERSATION_COORDINATION.md) — the current deterministic NLU-first routing, entity extraction, AI fallback, known coverage gaps, and benchmark source indicators.
- [Chat Message Idempotency](CHAT_MESSAGE_IDEMPOTENCY.md) — the client-generated UUID contract, Django duplicate handling, retry lifecycle, SQLite limitation, and PostgreSQL follow-up.
- [Persistent Reply Association](CHAT_MESSAGE_REPLY_ASSOCIATION.md) — the Django `reply_to` relationship, API contract, Drift persistence, UI pairing, migrations, and verification.

## Platform architecture specifications

These documents describe intended platform contracts. They do not imply that every capability has been implemented. See the [Platform Specifications Index](platform/README.md) for platform architecture, workflow, AI coordination, interaction protocol, GENUI, actions, application configuration, offline/synchronization, security/authentication, and error handling/observability. The extensibility document is a draft.

## Performance records

- [Local LLM Performance Baseline](performance/medchat_local_llm_performance_baseline.md) — recorded LiteRT-LM measurements, hardware context, NLU-versus-AI evaluation results, token usage, and optimization direction.

## Documentation conventions

- Treat implemented/current statements as descriptions of behavior at the documented revision.
- Treat planned/proposed/future/draft statements as design intent, not delivered functionality.
- The [Project Overview](PROJECT_OVERVIEW.md) and [Development Roadmap](DEVELOPMENT_ROADMAP.md) are the primary sources for cross-project status.
- Component-specific setup belongs in the relevant application guide; platform-wide design belongs in `platform/`.

## Modular prompt configuration

The Django backend's modular system prompt is implemented under `backends/django_chat/config/prompts/`. The nine modules are loaded by `apps.chat.prompt_builder.PromptBuilder` and assembled for final Gemma response generation. See the [Django Chat Backend Guide](backends/django_chat/README.md#modular-system-prompt-and-prompt-builder) and [Conversation Coordination and NLU](backends/django_chat/CONVERSATION_COORDINATION.md#10-modular-prompt-assembly-4-december-2026) for the module order, runtime boundaries, and verification status.
## Latest development checkpoint (12 December 2026)

Recent work includes supervised NLU classification, runtime intent-label alignment, physical-device verification, client-generated message UUIDs with server-side idempotency, and persistent USER-to-ASSISTANT reply associations. The latest recorded classifier evaluation was 50/50 (100.00%) on a fixed 50-example set, using 293 training examples; this is not a guarantee of accuracy on unseen messages.

Flutter persists a UUID v4 as `client_message_id` before submitting a message. Django enforces uniqueness per conversation, returns the existing message for duplicate completed requests, reports active processing with HTTP 202, rejects payload conflicts with HTTP 409, and permits retries of failed messages using the original key. Simultaneous first-time creation remains a known SQLite concurrency limitation and is deferred until PostgreSQL validation. A chat-specific `ChatSyncService` now resumes durable pending messages and deletion tombstones on chat initialization, connectivity restoration, app resume, and relevant chat operations. A continuously scheduled worker while the app is terminated, a general-purpose operation queue, and complete remote-history reconciliation remain future work. Assistant messages now expose a read-only `reply_to` UUID referencing the USER message they answer; Flutter persists the nullable association in Drift schema v7 and uses it for message grouping. See the [Persistent Reply Association guide](CHAT_MESSAGE_REPLY_ASSOCIATION.md) and the [Chat Message Idempotency guide](CHAT_MESSAGE_IDEMPOTENCY.md), [Flutter Client Guide](med_chat/README.md), [Project Overview](PROJECT_OVERVIEW.md), [Development Roadmap](DEVELOPMENT_ROADMAP.md), and [Conversation Coordination](backends/django_chat/CONVERSATION_COORDINATION.md).


## 9 December 2026 documentation update

The current implementation includes a first Django application-configuration endpoint for global settings and localized content. Flutter uses the saved language preference to display a transient Indonesian or English welcome message in a new chat. See the [Application Configuration Specification](platform/APPLICATION_CONFIGURATION_SPECIFICATION.md), [Flutter Client Guide](med_chat/README.md), and [Django Chat Backend Guide](backends/django_chat/README.md). The complete platform configuration lifecycle remains future work.

## Current development checkpoint (18 December 2026)

The backend `ConversationContextManager` supports doctor-availability and pharmacy-hours continuation, entity updates, task switching, explicit reset detection, timestamps/expiration, and entity provenance. Doctor availability now supports calendar-week and calendar-month searches; month ranges handle year rollover and override an earlier date range when explicitly requested. The developer-reported focused regression run across schedule presentation, availability phrasing, next-available coordination, and NLU/entity extraction passed 46 tests on 17 December 2026. This is not a full-suite result. See [Conversation Context Manager](CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md) and [Conversation Coordination and NLU](backends/django_chat/CONVERSATION_COORDINATION.md).

Facility discovery remains planned: a general facility question should list all registered facilities without carrying over doctor context, while a specialty-qualified facility question should list matching facilities only, without schedules. These behaviors are not implemented yet.


The voice-input composer now separates text and voice drafts, presents a six-line read-only transcript with a live Web Audio waveform, and offers explicit Discard and Submit actions. Both actions return to an empty text composer, and late recognition callbacks are ignored after leaving voice mode. See the [Voice Input Implementation](speech/VOICE_INPUT_IMPLEMENTATION_20261218.md) and [Speech Cross-Platform Test Plan](speech/CROSS_PLATFORM_TEST_PLAN.md).


## Current UI direction — 20 December 2026

MedChat is deliberately chat-first, with no traditional home dashboard. The primary navigation is Chat, Services, Status, and Notifications. The Flutter Client Guide and UI Guidelines document the two-row header, Chat title/actions row, account menu, initial splash and post-login transition, and debug-only Developer Settings. Notification unread counts are not implemented until a notification data source/API exists.


## Web administration

- [Web Admin Architecture](WEB_ADMIN_ARCHITECTURE.md) — React/Next.js frontend, Django API bridge, authentication, local development, and static deployment.
- [Django Web Admin API](../backends/django_chat/web_admin_api/README.md) — API endpoints, permissions, metadata, and custom form integration.
