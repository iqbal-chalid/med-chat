# MedChat — Project Overview

## 1. Vision

**A universal, server-driven conversational application platform.**

MedChat aims to provide one reusable Flutter client that can support different business applications. A business should primarily introduce a new experience by implementing backend capabilities, business rules, workflows, UI descriptions, and configuration—not by building a new set of Flutter screens for every business case.

Conversation connects users to application capabilities. Not every interaction needs to be a chatbot question and answer: the server may present a form, schedule, selection list, card collection, or another supported GENUI component. Users may respond through natural language or direct interaction.

## 2. Guiding principles

1. **Server-driven experience:** the server determines business-specific experiences and describes supported UI components.
2. **Generic Flutter runtime:** Flutter renders supported components, applies configuration, collects events, and provides native capabilities.
3. **Backend-owned business logic:** business rules, authorization, validation, workflow state, and action execution remain server-side.
4. **AI as coordinator:** AI interprets natural language and extracts parameters; it is not the business rules engine.
5. **User agency:** users can inspect options and accept, reject, modify, or redirect them.
6. **Flexible workflows:** workflows may be sequential, conditional, revisitable, or interrupted by a change in user intent.
7. **Provider neutrality:** client contracts and application behavior should not depend on a specific backend, authentication provider, or model vendor.
8. **Offline-first continuity:** local data and pending work remain useful offline, while the backend remains authoritative for business state.

## 3. Current repository layout

```text
med-chat/
├── med_chat/                 # Flutter client and Widgetbook
├── backends/
│   └── django_chat/          # Django modular-monolith backend
└── docs/                     # Project guides and platform specifications
```

Backend service directories follow `{technology}_{service}` naming. Django is the first implementation, not a permanent requirement for the client architecture.

## 4. Current implementation status

### Flutter client

- Flutter application with GoRouter and a persistent bottom navigation shell.
- Chat, Ongoing, Actions, and Profile destinations.
- Cubit-based state management.
- Drift local persistence for Demo chat and a remote repository path for Account chat.
- JWT-backed Account login and remote conversation/message integration.
- Multi-conversation history, session selection, new-session creation, and individual session deletion.
- Long-running request state, typing indicator, responsive message list, and transient per-conversation AI error display.
- A2UI/GENUI exploration, a native DoctorCard component, UI Playground, and a separate Widgetbook application.

### Django backend

- Django + Django REST Framework modular monolith.
- Built-in Django User credentials mapped to a separate application `Account` through `AuthIdentity`; no custom Django User model is used.
- SimpleJWT login and refresh endpoints.
- Account-scoped Conversation and Message APIs.
- `BaseResponder` abstraction with `SimpleResponder` and `GemmaResponder`.
- Gemma 4 E2B served locally through LiteRT-LM's OpenAI-compatible API; Flutter communicates with Django, not directly with LiteRT-LM.

### Healthcare domain foundation

The `apps.healthcare` Django app contains facility, department, doctor, doctor-assignment, medical-specialty, doctor-schedule, and appointment domain models. A seed command creates demonstration facilities, departments, doctors, assignments, and schedules for November and December 2026.

Doctor specialties are normalized into `MedicalSpecialty` records. A `DoctorAssignment` references a specialty, allowing a doctor to have different specialties at different facilities/assignments. A backend availability service queries matching doctors and schedules and accounts for confirmed appointments. Gemma can extract availability intent and present results grounded in this service data.

The current work is a healthcare domain and availability foundation, **not a complete appointment-booking product**. Appointment persistence/model/admin support exists, but public booking/list/cancellation API workflows and production booking safeguards are not complete.

### Calendar context for AI

Django supplies Gemma with the current date/time and a calendar context calculated in the configured `Asia/Jakarta` timezone. The context includes Monday-to-Sunday boundaries for the current and next week. A Django shell check confirmed the date ranges for 1 December 2026. However, mobile testing still produced an incorrect natural-language answer to a next-week question. This is a known unresolved limitation: supplying authoritative context does not guarantee that a language model will follow it. Deterministic calendar-question handling in Django remains a follow-up.

## 5. Responsibility boundaries

| Concern | Owner | Notes |
|---|---|---|
| Presentation and local interaction state | Flutter | Renders chat and supported UI; owns transient UI state. |
| Local cache and offline chat continuity | Flutter/Drift | Repository abstraction hides local persistence details. |
| Authentication validation and account ownership | Backend | JWT identifies the application account. |
| Healthcare data and availability rules | Backend | Django models/services are authoritative. |
| AI inference | Provider adapter | Gemma is current; another provider can replace it behind the responder boundary. |
| Workflow/action execution | Backend | Target architecture; not yet implemented as a general engine. |
| Server-driven UI | Backend contract + Flutter renderer | Exploration/specification exists; full live runtime integration is pending. |

## 6. Current AI request flow

For Account chat:

1. Flutter submits a user message to Django.
2. Django persists the USER message and prepares conversation context.
3. The responder is selected through `AI_PROVIDER`.
4. For normal chat, Django supplies the system prompt and dynamic date/time context to Gemma.
5. For recognized doctor-availability requests, Gemma extracts structured parameters; Django validates the date and queries the healthcare availability service; Gemma formats the verified result data.
6. Django persists the assistant response when generation succeeds.
7. Flutter refreshes conversation messages and displays the response.

The current responder returns plain text. A provider-neutral structured AI response contract, general action registry, and workflow orchestration are future work.

## 7. AI response evaluation and performance measurement

A development-only AI response integration/evaluation runner (`test_ai_responses.py`) exercises named prompt/conversation cases against the configured responder. Unlike the isolated Django unit/API tests, it uses Python's `unittest.TestCase` so the responder's Healthcare ORM queries can access the database configured by the active Django settings, including injected development data. It supports optional current-date and keyword validations, selected-case execution, a live selected-test counter (for example, `(2 of 4)`), and per-case elapsed/inference metrics. The runner is intentionally distinct from tests that use Django's isolated test database.

The evaluation report includes:

- Hardware context: CPU, logical processor count, installed memory, detected GPU, and operating system.
- Per-case timing: total test-case duration and inference duration.
- Token usage: input, output, and total tokens when the configured provider returns usage metadata.
- Output throughput: generated output tokens divided by the measured inference duration.
- A final per-test-case performance table with average and aggregate measurements.

Token counts are provider-reported values, not estimates based on character or word counts. If usage metadata is unavailable, the report displays `N/A`. For responder paths that make multiple inference calls for one user request (for example, availability intent extraction followed by response generation), usage must be accumulated across those calls and reset for each test case to make the per-case totals meaningful.

The measured `TOKENS/s` value in this application-level runner is average output throughput over the complete inference duration. It is not the same as LiteRT-LM's decode-only benchmark speed. Keep the application-level results separate from raw `litert-lm benchmark` results.

## 8. Verification snapshot

The latest recorded backend verification for the healthcare and AI-context work:

- `python manage.py check` completed without issues.
- `python manage.py seed_healthcare` created/updated 3 facilities, 11 departments, and 10 doctors with schedules covering 1 November–31 December 2026.
- `python manage.py test apps.healthcare` passed 10 tests.
- The complete Django test suite passed 35 tests.
- The dynamic calendar context function returned the expected current/next-week ranges in Django shell.
- Mobile testing showed that Gemma can still return an incorrect next-week date. This behavior is not considered fixed or verified.

These are development verification results, not production certification. Rerun tests against the exact submitted checkout.

## 9. Planned, not yet implemented

- Deterministic handling of calendar/date questions where exactness is required.
- Provider-neutral structured AI response contract.
- General action registry and secure action executor.
- General workflow engine and workflow instance persistence.
- Live server-driven GENUI rendering and structured component events.
- Complete appointment booking, listing, and cancellation APIs.
- Booking concurrency/overlap protection and a finalized appointment-slot policy.
- Robust client request ID/idempotency and retry correlation.
- Automatic token refresh and expired-session recovery.
- Production deployment, privacy, security, and clinical-safety hardening.

## 10. Non-goals for the current stage

- Building every business-specific screen directly in Flutter.
- Allowing arbitrary server-supplied executable code in the client.
- Giving an LLM unrestricted database access or execution authority.
- Requiring an LLM call for every button tap or deterministic transition.
- Treating the current prototype as production-ready healthcare software or using it with real patient data.

## 11. Documentation

- [Repository README](../README.md)
- [Documentation Index](README.md)
- [Development Roadmap](DEVELOPMENT_ROADMAP.md)
- [Flutter Client Guide](med_chat/README.md)
- [Django Backend Guide](backends/django_chat/README.md)
- [Healthcare Domain Guide](backends/django_chat/HEALTHCARE.md)
- [Platform Specifications](platform/README.md)
