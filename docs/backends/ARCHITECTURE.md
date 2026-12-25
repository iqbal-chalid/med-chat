# MedChat — Backend Architecture

**Status:** Current architecture and implementation record  
**Last updated:** 17 December 2026

## 1. Purpose

This document records how backend services are organized and distinguishes implemented functionality from possible future services. The repository uses `backends/` as the parent directory for backend services. Service directories follow `{technology}_{service}` naming. MedChat currently has one service: `backends/django_chat/`.

## 2. Repository organization

```text
med-chat/
├── med_chat/                       # Flutter frontend
├── backends/
│   └── django_chat/                # Current Django service
├── docs/
└── README.md
```

## 3. Current backend: `django_chat`

The service uses Django, Django REST Framework, Django ORM, and SimpleJWT. It is a modular monolith: one Django project and deployable application separated internally into Django apps.

```text
backends/django_chat/
├── config/                         # Django settings and root URLs
├── apps/
│   ├── accounts/                   # Account, AuthIdentity, authentication API
│   ├── chat/                       # Conversation, Message, NLU, coordination, responders
│   └── healthcare/                 # Facilities, doctors, specialties, schedules, appointments
├── requirements/
├── .env                            # Local secrets; ignored by Git
└── manage.py
```

### Accounts and identity

- Django's built-in User model stores credential identity.
- Application `Account` and `AuthIdentity` map application ownership to authentication identity.
- JWT claims identify the application account.
- Chat resources are scoped to the authenticated account.
- The project deliberately avoids a custom Django User model; application identity remains separate from provider-specific credentials.

### Chat

- Conversation and Message models use UUID primary keys.
- Message roles include USER, ASSISTANT, and SYSTEM.
- Client message creation is restricted to USER; assistant/system records are backend-owned.
- Message creation invokes `ConversationCoordinator` and stores its ASSISTANT response. Each generated ASSISTANT message stores a nullable self-reference (`reply_to`) to the USER message that triggered it; the serializer exposes this UUID as read-only API data.
- `apps.chat.nlu` contains the rule-based intent detector, entity extractor, and NLU engine.
- `apps.chat.coordination` applies deterministic handlers and invokes the configured responder only for unhandled messages.
- Conversation sessions receive sequential per-account numbers.

### AI responder

`apps.chat.responders` defines `BaseResponder`, `SimpleResponder`, `GemmaResponder`, `AIProviderError`, and `get_responder()`. The provider is selected through `AI_PROVIDER`. Gemma settings include endpoint, model, timeout, timezone, and system prompt.

Django supplies dynamic date/time/calendar context calculated in `Asia/Jakarta` to AI requests. Before the provider is called, `ConversationCoordinator` runs the rule-based NLU engine. The first deterministic rules cover greetings, selected date/time patterns, and a subset of doctor-availability requests. Exact date/time handling is partly deterministic, phrasing coverage still has gaps, and calendar-week ranges are now supported for doctor availability; weekend and arbitrary explicit ranges remain incomplete. Calendar questions that fall through to Gemma can still be answered incorrectly.

For recognized doctor-availability requests, the NLU layer extracts specialty/date/facility parameters and the coordinator calls the healthcare availability service directly. Missing/ambiguous parameters can result in clarification. The healthcare service remains the source of schedule truth; the AI model is not allowed to invent doctors or times.

### Healthcare

`apps.healthcare` contains HealthcareFacility, Department, Doctor, DoctorAssignment, MedicalSpecialty, DoctorSchedule, and Appointment. Specialty is normalized into a separate model and referenced from DoctorAssignment. A doctor may have different specialties at different assignments. The seed command creates demo data for 1 November through 31 December 2026. Availability queries use the specialty name/code and schedule data, and account for confirmed appointments.

The first booking API and overlap-validation slice is implemented, including doctor-level transactional locking and local mobile persistence. PostgreSQL concurrency verification and production booking hardening remain outstanding. See [Healthcare Domain Guide](django_chat/HEALTHCARE.md).

## 4. Modular monolith first

Keep the Django backend modular while development and deployment remain simpler as one service. Introduce a separate service only when there is a concrete need for independent deployment, scaling, runtime, ownership, or operational isolation. AI orchestration does not currently require a separate service. The NLU engine and conversation coordinator remain internal modules in the Django `apps.chat` package.

## 5. API boundary

The client-facing API should expose stable application concepts rather than Django ORM internals or LiteRT-LM-specific response structures. Authentication-provider identities, model-provider formats, and persistence implementation remain behind backend boundaries where practical.

The implemented API surface includes authentication and account-scoped conversation/message operations. Healthcare availability is currently exposed through the backend service/responder integration; a complete public healthcare REST API has not been established. Appointment create/list/cancel endpoints remain future work.

## 6. Security and operations

- Derive ownership from verified authentication, never from client-supplied account IDs.
- Validate all user/model input and authorize every protected operation.
- Treat model output as untrusted; never execute arbitrary model-generated code.
- Do not hold database transactions open while waiting for slow inference.
- Use idempotency for retried state-changing operations.
- Keep secrets in `.env`; never commit local environment files.
- CORS permissiveness, `DEBUG=True`, SQLite, and local HTTP are development-only. Production requires HTTPS, restrictive CORS/hosts, managed secrets, appropriate database/backups, rate limits, privacy review, and observability.

## 7. Verification snapshot

The recorded 1 December development verification includes `python manage.py check` with no issues, 10 passing healthcare tests, and 35 passing tests for the complete Django suite. The healthcare seed command reported 3 facilities, 11 departments, and 10 doctors. Rerun these commands against the submitted checkout.

## Related documentation

- [Backend Services Overview](README.md)
- [Django Chat Backend Guide](django_chat/README.md)
- [Conversation Coordination and NLU](django_chat/CONVERSATION_COORDINATION.md)
- [Healthcare Domain Guide](django_chat/HEALTHCARE.md)
- [Backend Application Architecture](../ARCHITECTURE.md)
- [Platform Specifications](../platform/README.md)
## 8 December 2026 — NLU-first runtime and mobile development topology

The current conversation pipeline combines rule-based intent detection with a scikit-learn classifier when the rule-based detector returns `UNKNOWN`. The classifier is a TF-IDF + Logistic Regression pipeline loaded once per Django process. Its five labels are `GREETING`, `DATE_TIME`, `FIND_AVAILABLE_DOCTORS`, `AI_REQUIRED`, and `OUT_OF_CONTEXT`. Deterministic greeting, date/time, and doctor-availability handling should avoid invoking Gemma; messages requiring generated healthcare information use the AI responder fallback. Keep the model's class labels, runtime `Intent` enum, and coordinator behavior aligned.

A physical mobile client has been tested against the Django development backend over the local network. In this topology the phone calls Django, while Django calls LiteRT-LM/Gemma on the development machine. Do not expose the inference endpoint directly to the phone or public network. The user's positive responsiveness feedback is qualitative; see the performance baseline for the verification note and measurement caveats.


## 9 December 2026 — Application configuration app

The Django modular monolith now includes `apps.configuration`. It exposes a public, read-only `GET /api/configuration/` endpoint. `AppSetting` represents global application settings, and `LocalizedContent` represents language-specific content such as `welcome_message`. The endpoint accepts a language query parameter and returns settings separately from localized content. This is an initial configuration capability; it does not yet implement the complete versioned/published configuration lifecycle described by the platform specification.


## 12 December 2026 — Persistent chat reply association

Migration `0007_message_reply_to` adds a nullable self-referencing foreign key to `Message`. The message-create flow assigns the originating USER message to the generated ASSISTANT response, and the API serializer exposes the related UUID through the read-only `reply_to` field. This complements, but is distinct from, `client_message_id` idempotency. See [Persistent Reply Association](../CHAT_MESSAGE_REPLY_ASSOCIATION.md).

## Conversation context manager implementation (17 December 2026)

`ConversationContextManager` is implemented for the current doctor-availability and pharmacy-hours task families. It handles supported follow-up retention, entity updates, task switching, explicit reset detection, timestamps/expiration, and entity provenance. It is not a general Action/Workflow engine; broader task schemas and lifecycle policies remain future work. Doctor availability supports calendar-week and calendar-month date ranges. Facility discovery remains a separate unimplemented feature. See [Conversation Context Manager](../CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md) and [Conversation Coordination](django_chat/CONVERSATION_COORDINATION.md).

## Web Admin integration

The React web Admin is a separate client. Its requests enter Django through `web_admin_api/`, a centralized frontend-independent API layer. This layer coordinates metadata, authentication, permissions, generic model operations, and custom-form handlers; it does not replace the domain apps or their business services. See [Web Admin Architecture](../WEB_ADMIN_ARCHITECTURE.md).
