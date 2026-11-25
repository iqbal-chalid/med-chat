# MedChat — Development Roadmap

## Overview

This roadmap records completed implementation milestones and the next stages of MedChat. Development proceeds incrementally: each milestone should establish a working foundation before additional complexity is introduced.

## Milestone 1 — Project Foundation

**Status: Completed**

- [x] Initialize Flutter project.
- [x] Configure application structure.
- [x] Configure GoRouter.
- [x] Create application theme and color definitions.
- [x] Add UI Playground route.
- [x] Add initial UI component dependencies.
- [x] Verify application runs successfully.

## Milestone 2 — Widgetbook and UI Development Environment

**Status: Completed**

- [x] Create separate Widgetbook Flutter application.
- [x] Configure MedChat as a local path dependency.
- [x] Configure viewport addon.
- [x] Configure Material theme addon.
- [x] Create initial component demonstrations.
- [x] Configure manual Widgetbook registration.
- [x] Verify Widgetbook with Flutter analysis.

## Milestone 3 — Local Infrastructure

**Status: Completed**

- [x] Add Drift database dependency.
- [x] Create `AppDatabase`.
- [x] Create Conversations and Messages tables.
- [x] Configure conversation-message relationship and cascade deletion.
- [x] Generate Drift database code.
- [x] Create SharedPreferences service.
- [x] Configure database access in the application.
- [x] Configure Drift Web assets (`sqlite3.wasm` and `drift_worker.js`).

## Milestone 4 — A2UI Integration

**Status: Completed**

- [x] Add `a2ui_core` and `a2ui_flutter` dependencies.
- [x] Explore `MessageProcessor`.
- [x] Integrate `basicCatalog()` and `A2uiSurface`.
- [x] Create A2UI smoke test.
- [x] Implement native DoctorCard component and widget tests.
- [x] Create A2UI Text, Button, and Card demonstrations.
- [x] Add DoctorCard to Widgetbook.

The complete AI-to-A2UI workflow inside live chat remains future work.

## Milestone 5 — Chat UI and State Management

**Status: Completed**

- [x] Create ChatMessage model and chat UI components.
- [x] Create ChatPage.
- [x] Support sending user messages and starting a new chat.
- [x] Add ChatState and ChatCubit.
- [x] Connect ChatPage to ChatCubit.
- [x] Add Cubit tests.
- [x] Verify chat interactions in the running application.

## Milestone 6 — Demo Authentication and Session Lifecycle

**Status: Completed**

- [x] Add `AuthMode` and `AppUser`.
- [x] Define `AuthRepository`.
- [x] Implement `AuthSessionStorage` using SharedPreferences.
- [x] Implement `DemoAuthRepository`.
- [x] Add `AuthState` and `AuthCubit`.
- [x] Implement demo login using `demo` / `demo`.
- [x] Restore a saved demo session at application startup.
- [x] Implement logout and clear the saved session.
- [x] Connect authentication state to login/chat navigation.
- [x] Keep Account mode visible as a future remote-auth option.

**Scope note:** remote account authentication is not implemented. Account mode remains a UI placeholder.

## Milestone 7 — Local Chat Persistence

**Status: Completed**

- [x] Add `userId` to the Conversations table.
- [x] Upgrade the Drift schema to version 2.
- [x] Define `ChatRepository` and implement `DriftChatRepository`.
- [x] Integrate repository operations with `ChatCubit`.
- [x] Load conversations for the active local user.
- [x] Create a conversation when a user has no existing conversation.
- [x] Seed sample messages for a new demo user.
- [x] Persist user messages and load messages from Drift.
- [x] Update conversation timestamps when messages are added.
- [x] Add New Chat behavior.
- [x] Add demo-only Reset Demo Data behavior.
- [x] Scope conversation queries and bulk deletion by local user ID.
- [x] Configure and verify Drift Web worker/WASM paths.
- [x] Manually verify chat persistence across browser reloads.

**Known limitations:** AI response generation is not connected; Account mode has no remote authentication; local user ID filtering is not a production security boundary; the observed empty-chat reset behavior was deferred for later review.

## Milestone 8 — Backend Repository and Django CRUD Foundation

**Status: Completed for initial CRUD scope**

- [x] Establish `backends/` as the repository parent for backend services.
- [x] Adopt `{technology}_{service}` directory naming.
- [x] Create the first service at `backends/django_chat/`.
- [x] Create Django project package `config`.
- [x] Organize application code under `apps/` and create `apps.chat`.
- [x] Install and configure Django REST Framework.
- [x] Implement Conversation model, serializer, admin registration, and CRUD API.
- [x] Implement Message model, serializer, admin registration, and CRUD API.
- [x] Define UUID primary keys for backend Conversation and Message records.
- [x] Define Message-to-Conversation foreign key with cascade deletion.
- [x] Add chronological Message ordering and a `(conversation, created_at)` index.
- [x] Manually test Conversation and Message CRUD endpoints using `curl`.

**Verification:** the developer manually tested create, list, retrieve, update (`PUT` and `PATCH`), and delete operations for both resources on 25 November 2026. These are manual API checks; automated Django tests are still pending.

**Important limitations:** authentication, authorization, per-user ownership filtering, automated backend tests, and Flutter integration are not part of this completed CRUD milestone.

## Milestone 9 — Backend Security and Automated API Tests

**Status: Next**

- [ ] Select an authentication provider or trusted identity mechanism.
- [ ] Implement server-side credential/token verification.
- [ ] Derive user identity from the verified request principal.
- [ ] Stop trusting client-supplied `external_user_id` for ownership.
- [ ] Scope conversation list/detail/update/delete to the authenticated owner.
- [ ] Scope message operations through the owning conversation.
- [ ] Add serializer validation and API error-handling tests.
- [ ] Add automated tests for CRUD behavior and cross-user access denial.
- [ ] Review environment configuration and development/production settings.

Do not expose the current development API publicly or use it with real patient data before these controls are implemented and reviewed.

## Milestone 10 — Flutter/Backend Integration

**Status: Planned**

- [ ] Define the client/server API contract and error format.
- [ ] Add a centralized HTTP client.
- [ ] Implement remote data sources behind the existing repository abstractions.
- [ ] Decide how local Drift data and remote records relate.
- [ ] Define offline behavior, synchronization, and conflict handling.
- [ ] Integrate authenticated API requests after backend authentication is ready.
- [ ] Add client-side tests for remote data sources and repository behavior.

## Milestone 11 — AI Integration

**Status: Planned**

- [ ] Define an AI service abstraction and API contract.
- [ ] Evaluate local and remote model options.
- [ ] Explore Gemma and on-device inference where relevant.
- [ ] Define conversation context management.
- [ ] Send user messages to the AI service.
- [ ] Receive and persist assistant responses.
- [ ] Display assistant responses in the chat UI.
- [ ] Handle loading, errors, cancellation, and potentially streaming responses.
- [ ] Add AI service tests.

The AI service should remain independent of the chat UI and healthcare business logic. Whether AI orchestration initially belongs in Django or later becomes a separate service remains undecided.

## Milestone 12 — Dynamic UI with A2UI

**Status: Planned**

- [ ] Define the AI-to-A2UI response contract.
- [ ] Represent structured A2UI content in the chat message model.
- [ ] Render A2UI surfaces inside the conversation.
- [ ] Support component actions and events.
- [ ] Handle component event responses.
- [ ] Add reusable healthcare components.
- [ ] Test dynamic rendering and interactions.

Potential components include DoctorCard, AppointmentCard, AvailabilitySelector, AppointmentConfirmation, and PatientInformationCard.

## Milestone 13 — Healthcare Workflows

**Status: Planned**

- [ ] Define doctor data models and services.
- [ ] Implement doctor discovery and details.
- [ ] Define appointment data models.
- [ ] Implement appointment availability.
- [ ] Implement appointment booking and confirmation.
- [ ] Implement appointment management.
- [ ] Implement patient profile.
- [ ] Add business logic and tests.

Initial implementations may use simulated data. Real patient data should not be introduced without appropriate privacy and security controls.

## Milestone 14 — Quality and Production Readiness

**Status: Planned**

- [ ] Review application and backend architecture.
- [ ] Expand unit, widget, API, and integration test coverage.
- [ ] Review performance and accessibility.
- [ ] Review application security and privacy.
- [ ] Add appropriate logging and error reporting.
- [ ] Prepare release configuration.
- [ ] Test on supported Android, iOS, and web targets as applicable.
- [ ] Conduct healthcare safety and regulatory review appropriate to the intended deployment.

## Development Principles

1. Keep the application working as development progresses.
2. Complete and verify foundational work before adding complexity.
3. Keep UI, state management, data access, and backend responsibilities separate.
4. Prefer Cubit for straightforward Flutter feature state management.
5. Use Drift for structured local persistence.
6. Start the backend as a modular monolith; split services only when justified.
7. Keep AI integration independent of healthcare business rules.
8. Distinguish manual verification from automated test coverage.
9. Avoid introducing abstractions before they provide practical value.
10. Treat healthcare information as sensitive.

## Current Development Position

Milestones 1–8 have been completed to their documented scope. The immediate next milestone is **Milestone 9 — Backend Security and Automated API Tests**. The existing backend CRUD endpoints are functional in local development, but they are not authenticated or authorized and are not ready for public exposure.

On 25 November 2026, the developer reported a clean Flutter analysis run and 16 passing Flutter tests. Conversation and Message CRUD were manually verified with `curl`; automated Django tests remain outstanding.
