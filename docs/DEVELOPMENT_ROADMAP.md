# MedChat — Development Roadmap

## Overview

This roadmap records completed implementation milestones and the next stages of MedChat. Development proceeds incrementally: each milestone should establish a working foundation before additional complexity is introduced.

## Milestone 1 — Project Foundation

<badge color="success">Completed</badge>

- [x] Initialize Flutter project.
- [x] Configure application structure.
- [x] Configure GoRouter.
- [x] Create application theme and color definitions.
- [x] Add UI Playground route.
- [x] Add initial UI component dependencies.
- [x] Verify application runs successfully.

## Milestone 2 — Widgetbook and UI Development Environment

<badge color="success">Completed</badge>

- [x] Create separate Widgetbook Flutter application.
- [x] Configure MedChat as a local path dependency.
- [x] Configure viewport addon.
- [x] Configure Material theme addon.
- [x] Create initial component demonstrations.
- [x] Configure manual Widgetbook registration.
- [x] Verify Widgetbook with Flutter analysis.

## Milestone 3 — Local Infrastructure

<badge color="success">Completed</badge>

- [x] Add Drift database dependency.
- [x] Create `AppDatabase`.
- [x] Create Conversations table.
- [x] Create Messages table.
- [x] Configure conversation-message relationship and cascade deletion.
- [x] Generate Drift database code.
- [x] Create SharedPreferences service.
- [x] Configure database access in the application.
- [x] Configure Drift Web assets (`sqlite3.wasm` and `drift_worker.js`).

The database is now used by the chat feature; see Milestone 7.

## Milestone 4 — A2UI Integration

<badge color="success">Completed</badge>

- [x] Add `a2ui_core` dependency.
- [x] Add `a2ui_flutter` dependency.
- [x] Explore `MessageProcessor`.
- [x] Integrate `basicCatalog()`.
- [x] Integrate `A2uiSurface`.
- [x] Create A2UI smoke test.
- [x] Implement native DoctorCard component.
- [x] Add DoctorCard widget tests.
- [x] Create A2UI Text demonstration.
- [x] Create A2UI Button demonstration.
- [x] Create A2UI Card demonstration.
- [x] Add DoctorCard to Widgetbook.

The complete AI-to-A2UI workflow inside live chat remains future work.

## Milestone 5 — Chat UI and State Management

<badge color="success">Completed</badge>

- [x] Create ChatMessage model.
- [x] Implement ChatAppBar.
- [x] Implement MessageBubble.
- [x] Implement MessageList.
- [x] Implement MessageInput.
- [x] Create ChatPage.
- [x] Support sending user messages.
- [x] Support starting a new chat.
- [x] Add ChatState and ChatCubit.
- [x] Connect ChatPage to ChatCubit.
- [x] Add Cubit tests.
- [x] Verify chat interactions in the running application.

## Milestone 6 — Demo Authentication and Session Lifecycle

<badge color="success">Completed</badge>

- [x] Add `AuthMode` and `AppUser`.
- [x] Define `AuthRepository`.
- [x] Implement `AuthSessionStorage` using SharedPreferences.
- [x] Implement `DemoAuthRepository`.
- [x] Add `AuthState` and `AuthCubit`.
- [x] Implement demo login using `demo` / `demo`.
- [x] Restore a saved demo session at application startup.
- [x] Implement logout and clear the saved session.
- [x] Connect authentication state to login/chat navigation.
- [x] Keep Account mode visible in the UI as a future remote-auth option.

**Scope note:** remote account authentication is not implemented. The Account login option is currently a placeholder.

## Milestone 7 — Local Chat Persistence

<badge color="success">Completed</badge>

- [x] Add `userId` to the Conversations table.
- [x] Upgrade the Drift schema to version 2.
- [x] Define `ChatRepository`.
- [x] Implement `DriftChatRepository`.
- [x] Integrate repository operations with `ChatCubit`.
- [x] Load conversations for the active user.
- [x] Create a conversation when a user has no existing conversation.
- [x] Seed sample messages for a new demo user.
- [x] Persist user messages.
- [x] Load messages from Drift.
- [x] Update conversation timestamps when messages are added.
- [x] Add New Chat behavior.
- [x] Add demo-only Reset Demo Data behavior.
- [x] Scope conversation queries and bulk deletion by user ID.
- [x] Configure and verify Drift Web worker/WASM paths.
- [x] Manually verify chat persistence across browser reloads.

**Known limitations:**
- AI response generation is not connected.
- The Account mode has no remote authentication implementation.
- Local `userId` filtering is not a substitute for server-side authorization.
- The reset interaction is implemented, but its observed empty-chat behavior was deferred for later review.

## Milestone 8 — Remote Backend Foundation

<badge color="warning">Next</badge>

Introduce the backend integration needed for remote accounts and future AI/healthcare services.

### Proposed tasks

- [ ] Define backend responsibilities and API boundaries.
- [ ] Design authentication and session API contracts.
- [ ] Implement remote account authentication.
- [ ] Add a centralized HTTP client.
- [ ] Define remote conversation and message endpoints.
- [ ] Enforce conversation ownership on the server.
- [ ] Define error handling and network failure behavior.
- [ ] Decide how local data behaves when a user signs out or changes account.
- [ ] Document the local/remote synchronization strategy before implementing sync.

The backend must derive the authenticated user identity from its verified session and must not trust a client-supplied user ID for authorization.

## Milestone 9 — AI Integration

<badge color="info">Planned</badge>

- [ ] Define an AI service abstraction.
- [ ] Evaluate local and remote model options.
- [ ] Explore Gemma and on-device inference where relevant.
- [ ] Define conversation context management.
- [ ] Send user messages to the AI service.
- [ ] Receive and persist assistant responses.
- [ ] Display assistant responses in the chat UI.
- [ ] Handle loading, errors, and cancellation.
- [ ] Consider streaming responses.
- [ ] Add AI service tests.

The AI service should remain independent of the chat UI and healthcare business logic.

## Milestone 10 — Dynamic UI with A2UI

<badge color="info">Planned</badge>

- [ ] Define the AI-to-A2UI response contract.
- [ ] Represent structured A2UI content in the chat message model.
- [ ] Render A2UI surfaces inside the conversation.
- [ ] Support component actions and events.
- [ ] Handle component event responses.
- [ ] Add reusable healthcare components.
- [ ] Test dynamic rendering and interactions.

Potential components include DoctorCard, AppointmentCard, AvailabilitySelector, AppointmentConfirmation, and PatientInformationCard.

## Milestone 11 — Healthcare Workflows

<badge color="info">Planned</badge>

- [ ] Define doctor data models and services.
- [ ] Implement doctor discovery and details.
- [ ] Define appointment data models.
- [ ] Implement appointment availability.
- [ ] Implement appointment booking and confirmation.
- [ ] Implement appointment management.
- [ ] Implement patient profile.
- [ ] Add business logic and tests.

Initial implementations may use simulated data. Real patient data should not be introduced without appropriate privacy and security controls.

## Milestone 12 — Quality and Production Readiness

<badge color="info">Planned</badge>

- [ ] Review application and backend architecture.
- [ ] Expand unit, widget, and integration test coverage.
- [ ] Review performance and accessibility.
- [ ] Review application security and privacy.
- [ ] Add appropriate logging and error reporting.
- [ ] Prepare release configuration.
- [ ] Test on supported Android, iOS, and web targets as applicable.
- [ ] Conduct healthcare safety and regulatory review appropriate to the intended deployment.

## Development Principles

1. Keep the application working as development progresses.
2. Complete and verify foundational work before adding complexity.
3. Keep UI, state management, and data access responsibilities separate.
4. Prefer Cubit for straightforward feature state management.
5. Use Drift for structured local persistence.
6. Keep AI integration independent of healthcare business rules.
7. Use Widgetbook for visual inspection of reusable components.
8. Test meaningful behavior and verify with `flutter analyze` and `flutter test`.
9. Avoid introducing abstractions before they provide practical value.
10. Treat healthcare information as sensitive.

## Current Development Position

Milestones 1–7 are complete. On 25 November 2026, the developer reported a clean `flutter analyze` run and 16 passing tests.

**The next milestone is Milestone 8 — Remote Backend Foundation.** Begin by agreeing on backend responsibilities and API contracts, then implement remote authentication and the HTTP integration. AI integration and healthcare workflows remain separate subsequent milestones.
