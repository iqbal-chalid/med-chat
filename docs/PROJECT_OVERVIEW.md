# MedChat — Project Overview

## 1. Vision

**A universal, server-driven conversational application platform.**

MedChat aims to provide one reusable Flutter client that can support different business applications. A business should primarily be able to introduce a new experience by implementing backend capabilities, business rules, workflows, UI descriptions, and configuration—not by building a new set of Flutter screens for every business case.

Conversation is the glue between the user and application capabilities. It is not necessary for every interaction to be a chatbot question and answer. The server may present a form, schedule, selection list, card collection, or another supported GENUI component. Users can respond through natural language or direct interaction with those components.

## 2. Guiding principles

1. **Server-driven experience:** the server determines the business-specific experience and describes supported UI components.
2. **Generic Flutter runtime:** Flutter renders the supported component catalog, applies configuration, collects events, and provides native capabilities.
3. **Backend-owned business logic:** business rules, authorization, validation, workflow state, and action execution remain on the server.
4. **AI as coordinator:** AI interprets natural language, extracts parameters, and selects/recommends capabilities. It does not become the business rules engine.
5. **User agency:** users inspect options and can accept, reject, modify, or redirect them.
6. **Flexible workflows:** a workflow may be sequential, conditional, revisitable, or interrupted by a change in user intent.
7. **Provider neutrality:** Gemma is an initial provider. Application contracts should not depend on a particular model or inference runtime.
8. **Deterministic paths:** simple widget interactions and known workflow transitions should not require an LLM call when application logic can handle them.
9. **Declarative UI:** server-provided UI descriptions must use an allowlisted component protocol, not arbitrary executable code.

## 3. Product scope

### Current prototype

- Flutter client with Demo and Account modes and four authenticated navigation destinations: Chat, Ongoing, Actions, and Profile.
- Chat remains the primary conversational experience; conversation history is accessed within Chat rather than through a separate bottom-navigation destination.
- Ongoing currently provides Active and History placeholder tabs; workflow data integration is not implemented.
- Actions is a placeholder for directly initiated capabilities; the Action Registry is not implemented.
- Profile displays account information and provides logout.
- Local Drift persistence for Demo chat.
- Django/DRF Account authentication and chat APIs.
- Local Gemma 4 E2B inference through LiteRT-LM.
- Backend responder abstraction.
- Basic A2UI/GENUI and Widgetbook exploration.

### Intended platform

- Server-side action/capability registry.
- Server-owned workflow definitions and workflow state.
- Provider-neutral AI interpretation contract.
- Dynamic, declarative GENUI descriptions.
- Server-provided theme and branding configuration.
- Generic Flutter rendering and event submission.
- Business-specific backend modules that can support healthcare, retail, logistics, hospitality, and other domains.

## 4. User interaction model

A typical interaction cycle:

1. The user expresses a goal in natural language or interacts with a component.
2. The application provides relevant context to AI when natural-language interpretation is needed.
3. AI interprets intent and proposes a capability/transition, or asks for clarification.
4. The backend coordinates the action using its registry and business logic.
5. The application returns data and/or a UI description.
6. Flutter renders the available options.
7. The user accepts, rejects, changes, or redirects the proposed path.
8. The workflow continues, branches, revisits a prior step, or ends.

A single user goal may involve a workflow with multiple independent actions and inputs. The workflow is not required to be a fixed linear wizard. User widget events can advance the workflow directly without asking AI to reinterpret an unambiguous selection.

## 5. Example: appointment booking

An appointment workflow could include:

- Determine specialty.
- Find doctors.
- Present available doctors.
- Find available dates and times.
- Present schedule options.
- Collect the user's selection.
- Present a review/confirmation step.
- Confirm the booking after the required user approval.

The user may ask for another doctor, change the date, add context, or abandon the booking at any point. The backend owns the workflow state and decides which transitions are valid. AI helps interpret flexible natural-language changes. The user decides whether the offered option is acceptable.

This is an illustrative future workflow; appointment booking is not currently implemented.

## 6. Responsibility boundaries

| Concern | Owner |
|---|---|
| User intent interpretation | AI, with backend-provided context |
| Action catalog and definitions | Backend |
| Workflow definitions and state | Backend |
| Business rules and authorization | Backend |
| Data validation and execution | Backend |
| UI descriptions and theme configuration | Backend |
| Rendering supported components | Flutter |
| Native/device capabilities | Flutter |
| Accept/reject/change/redirect decisions | End user |
| AI provider implementation | Replaceable provider adapter |

## 7. Current implementation status

### Implemented and verified

- Flutter Demo and Account authentication modes.
- Remote Account login against Django JWT endpoint.
- Drift local chat repository and Django remote chat repository.
- Django Account/AuthIdentity mapping using built-in Django User credentials.
- Conversation and Message APIs scoped to the authenticated account.
- USER message submission triggers a backend responder.
- Simple and Gemma responder implementations behind a common interface.
- Local LiteRT-LM endpoint successfully invoked by Django.
- Assistant response persisted by Django.
- Flutter optimistic user message, sending state, typing indicator, and disabled input while sending.
- Flutter remains scrollable and responsive during long inference.
- Django chat test suite: 17 passing tests; Flutter analyze: no issues after recent state changes.

### Planned, not implemented

- Canonical AI Response Contract.
- Action registry and executor.
- Workflow engine/state model.
- Server-driven theme/configuration API.
- Generic GENUI protocol for dynamic server-provided interfaces.
- Live AI-assisted workflow orchestration.
- Business-domain modules and real appointment workflows.

## 8. Technology overview

- Flutter/Dart, flutter_bloc/Cubit, GoRouter, Dio.
- Drift/SQLite, SharedPreferences, flutter_secure_storage.
- Material 3 and current component experiments.
- A2UI/GENUI exploration and Widgetbook.
- Django, Django REST Framework, SimpleJWT.
- LiteRT-LM 0.20.0 and Gemma 4 E2B (local development inference).

## 9. Non-goals for the current stage

- Building every business-specific screen directly in Flutter.
- Allowing arbitrary server-supplied executable code in the client.
- Giving the LLM unrestricted access to business data or execution.
- Requiring an LLM call for every button tap or workflow transition.
- Treating the current prototype as production-ready healthcare software.


## 10. Documentation

- [Repository README](../README.md)
- [Documentation Index](README.md)
- [Flutter Client Guide](med_chat/README.md)
- [Backend Services](backends/README.md)
- [Platform Specifications](platform/README.md)
- [Development Roadmap](DEVELOPMENT_ROADMAP.md)


## Conversation sessions and message failure handling

The current Flutter chat supports multiple conversation sessions. Users can open conversation history, select a session, start a new session, and delete an individual session. Account conversations use backend-assigned sequential session numbers; numbering is maintained per account and deleted numbers are not reused. Titles are generated from the first user message and remain stable after that initial title is assigned.

Sending operations are tracked per conversation. This allows a user to switch sessions while a request is pending and to send in a different session without conflating the two operations. Asynchronous selection guards prevent an older conversation load from replacing a more recent selection.

AI-provider failure is distinct from failure to save the user's message. The Django backend may persist the USER message before provider generation fails. Flutter reloads the conversation to reconcile that persisted message and displays a transient error panel beneath the corresponding message. The panel provides a friendly default explanation and expandable technical details. The error is client state, not a persisted chat message.

The current client correlates a failed request with a reloaded user message using message content when the server-generated message ID differs from the optimistic local ID. A shared client request ID/idempotency contract is a future improvement for reliable correlation and safe retries, particularly when identical messages can be submitted.
