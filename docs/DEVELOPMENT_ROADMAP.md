# MedChat — Development Roadmap

## Overview

This roadmap describes the planned development stages of MedChat, from the initial Flutter foundation to a functional AI-powered healthcare assistant.

Development follows an incremental approach. Each milestone should establish a working foundation before introducing additional complexity.

## Milestone 1 — Project Foundation

<badge color="success">Completed</badge>

Establish the Flutter application structure, navigation, theme, and development environment.

### Tasks

- [x] Initialize Flutter project.
- [x] Configure application structure.
- [x] Configure GoRouter.
- [x] Create application theme and color definitions.
- [x] Add UI Playground route.
- [x] Add initial UI component dependencies.
- [x] Verify application runs successfully.

## Milestone 2 — Widgetbook and UI Development Environment

<badge color="success">Completed</badge>

Create a separate environment for developing and visually inspecting reusable UI components.

### Tasks

- [x] Create separate Widgetbook Flutter application.
- [x] Configure MedChat as a local path dependency.
- [x] Configure viewport addon.
- [x] Configure Material theme addon.
- [x] Create initial component demonstrations.
- [x] Configure manual Widgetbook registration.
- [x] Verify Widgetbook using Flutter analysis.

## Milestone 3 — Local Infrastructure

<badge color="success">Completed</badge>

Establish the local persistence foundation and application preference management.

### Tasks

- [x] Add Drift database dependency.
- [x] Create AppDatabase.
- [x] Create Conversations table.
- [x] Create Messages table.
- [x] Configure conversation-message relationship.
- [x] Configure cascade deletion.
- [x] Generate Drift database code.
- [x] Add database tests.
- [x] Create SharedPreferences service.
- [x] Add preferences service tests.

### Notes

The database foundation is implemented and tested. ChatCubit is not yet connected to Drift.

## Milestone 4 — A2UI Integration

<badge color="success">Completed</badge>

Explore A2UI as the foundation for rendering structured interactive UI in conversations.

### Tasks

- [x] Add a2ui_core dependency.
- [x] Add a2ui_flutter dependency.
- [x] Integrate MessageProcessor.
- [x] Integrate basicCatalog().
- [x] Integrate A2uiSurface.
- [x] Create A2UI smoke test.
- [x] Implement native DoctorCard component.
- [x] Add DoctorCard widget tests.
- [x] Create A2UI Text demonstration.
- [x] Create A2UI Button demonstration.
- [x] Create A2UI Card demonstration.
- [x] Add DoctorCard to Widgetbook.

### Notes

A2UI integration and component demonstrations are working. The complete AI-to-A2UI workflow is not yet implemented.

## Milestone 5 — Chat UI and State Management

<badge color="success">Completed</badge>

Build the initial conversational interface and introduce Cubit-based state management.

### Tasks

- [x] Create ChatMessage model.
- [x] Implement ChatAppBar.
- [x] Implement MessageBubble.
- [x] Implement MessageList.
- [x] Implement MessageInput.
- [x] Create initial ChatPage.
- [x] Support sending user messages.
- [x] Support starting a new chat.
- [x] Add ChatState.
- [x] Add ChatCubit.
- [x] Connect ChatPage to ChatCubit.
- [x] Add ChatCubit unit tests.
- [x] Verify chat interactions in the running application.

### Notes

The current chat implementation manages messages in memory.

Assistant messages are currently sample data. Actual AI responses and conversation persistence are not implemented.

## Milestone 6 — Chat Data Layer

<badge color="warning">Next</badge>

Connect the chat state management layer to the existing Drift database.

### Tasks

- [ ] Define ChatRepository.
- [ ] Implement Drift-backed chat data access.
- [ ] Integrate ChatRepository with ChatCubit.
- [ ] Create conversations.
- [ ] Save user messages.
- [ ] Load conversation messages.
- [ ] Implement conversation history.
- [ ] Update conversation timestamps.
- [ ] Support clearing or deleting conversations.
- [ ] Add repository tests.
- [ ] Add Cubit tests for asynchronous data operations.

### Expected architecture

```text id="f85ykr"
ChatPage
   |
   v
ChatCubit
   |
   v
ChatRepository
   |
   v
AppDatabase (Drift)
```

## Milestone 7 — AI Integration

<badge color="info">Planned</badge>

Introduce an AI service for generating assistant responses.

### Tasks

- [ ] Define AI service abstraction.
- [ ] Evaluate local and remote model options.
- [ ] Explore Gemma and on-device inference.
- [ ] Implement conversation context management.
- [ ] Send user messages to the AI service.
- [ ] Receive assistant responses.
- [ ] Display assistant responses in Chat UI.
- [ ] Handle loading and error states.
- [ ] Support streaming responses if appropriate.
- [ ] Add AI service tests.

### Notes

The AI service should remain independent of the chat UI and healthcare business logic.

## Milestone 8 — Dynamic UI with A2UI

<badge color="info">Planned</badge>

Connect AI-generated structured responses to the A2UI rendering system.

### Tasks

- [ ] Define the AI-to-A2UI response contract.
- [ ] Integrate structured A2UI responses into chat messages.
- [ ] Render A2UI surfaces inside the conversation.
- [ ] Support interactive component actions.
- [ ] Handle component events and responses.
- [ ] Add reusable healthcare components.
- [ ] Test dynamic UI rendering and interactions.

### Potential components

- DoctorCard.
- AppointmentCard.
- AvailabilitySelector.
- AppointmentConfirmation.
- PatientInformationCard.

These components are examples of possible future functionality.

## Milestone 9 — Healthcare Workflows

<badge color="info">Planned</badge>

Introduce healthcare-specific functionality independently of AI conversation management.

### Tasks

- [ ] Define doctor data models.
- [ ] Implement doctor discovery.
- [ ] Implement doctor details.
- [ ] Define appointment data models.
- [ ] Implement appointment availability.
- [ ] Implement appointment booking.
- [ ] Implement appointment management.
- [ ] Implement patient profile.
- [ ] Add relevant business logic and tests.

Initial implementations may use simulated data.

## Milestone 10 — Backend Integration

<badge color="info">Planned</badge>

Introduce backend services when the prototype requires remote data, authentication, or multi-device synchronization.

### Tasks

- [ ] Define backend API contracts.
- [ ] Implement authentication.
- [ ] Integrate remote data sources.
- [ ] Synchronize local and remote conversations where appropriate.
- [ ] Integrate doctor and appointment services.
- [ ] Design secure patient data handling.
- [ ] Implement error handling and network resilience.

## Milestone 11 — Quality and Production Readiness

<badge color="info">Planned</badge>

Prepare the application for broader testing and potential production use.

### Tasks

- [ ] Review application architecture.
- [ ] Expand unit and widget test coverage.
- [ ] Add integration tests for important workflows.
- [ ] Review performance.
- [ ] Review accessibility.
- [ ] Review application security and privacy.
- [ ] Add logging and error reporting.
- [ ] Prepare release configuration.
- [ ] Test on supported Android and iOS devices.

## Development Principles

The following principles guide the implementation:

1. Work incrementally and maintain a working application.
2. Complete and verify foundational work before introducing additional complexity.
3. Keep UI, state management, and data access responsibilities separate.
4. Prefer Cubit for straightforward feature state management.
5. Use Drift for structured local persistence.
6. Keep AI integration independent of healthcare business rules.
7. Use Widgetbook for visual inspection of reusable components.
8. Write tests for meaningful behavior and business logic.
9. Avoid introducing architectural abstractions before they provide practical value.
10. Treat healthcare information as sensitive.

---

## Current Development Position

The project has completed its initial foundation, local infrastructure, A2UI exploration, and first Chat UI implementation.

**The next milestone is Milestone 6 — Chat Data Layer.**

The immediate objective is to connect ChatCubit to the existing Drift database through a ChatRepository, enabling conversations and messages to persist locally before implementing AI integration.
