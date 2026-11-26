# MedChat — Development Roadmap

**Last updated:** 26 November 2026

## Overview

This roadmap records completed implementation milestones, current work, and future stages. Development proceeds incrementally: verify a working foundation before adding the next layer of functionality. In particular, complete the ordinary non-AI chat lifecycle before selecting or integrating an AI provider.

## Milestone 1 — Project Foundation

**Status: Completed**

- [x] Initialize Flutter project and application structure.
- [x] Configure GoRouter.
- [x] Create application theme and color definitions.
- [x] Add UI Playground route.
- [x] Add initial UI component dependencies.
- [x] Verify the application runs.

## Milestone 2 — Widgetbook and UI Development Environment

**Status: Completed**

- [x] Create a separate Widgetbook Flutter application.
- [x] Configure MedChat as a local path dependency.
- [x] Configure viewport and Material theme addons.
- [x] Create initial component demonstrations.
- [x] Configure manual Widgetbook registration.
- [x] Verify Widgetbook with Flutter analysis.

## Milestone 3 — Local Infrastructure

**Status: Completed**

- [x] Add Drift database dependency and create `AppDatabase`.
- [x] Create Conversations and Messages tables.
- [x] Configure conversation-message relationship and cascade deletion.
- [x] Generate Drift database code.
- [x] Create SharedPreferences service.
- [x] Configure database access in the application.
- [x] Configure Drift Web assets (`sqlite3.wasm` and `drift_worker.js`).

## Milestone 4 — A2UI Integration and Component Exploration

**Status: Completed for exploration scope**

- [x] Add `a2ui_core` and `a2ui_flutter` dependencies.
- [x] Explore `MessageProcessor`, `basicCatalog()`, and `A2uiSurface`.
- [x] Create A2UI smoke test.
- [x] Implement native DoctorCard component and widget tests.
- [x] Create A2UI Text, Button, and Card demonstrations.
- [x] Add DoctorCard to Widgetbook.

The complete AI-to-A2UI workflow inside live chat remains future work.

## Milestone 5 — Chat UI and State Management

**Status: Completed for initial chat UI**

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

## Milestone 7 — Local Chat Persistence

**Status: Completed for Demo mode**

- [x] Add `userId` to the Conversations table and upgrade Drift schema to version 2.
- [x] Define `ChatRepository` and implement `DriftChatRepository`.
- [x] Load conversations for the active local user.
- [x] Create a conversation when a demo user has none.
- [x] Seed sample messages for a new demo user.
- [x] Persist user messages and load messages from Drift.
- [x] Update conversation timestamps when messages are added.
- [x] Add New Chat behavior.
- [x] Add demo-only Reset Demo Data behavior.
- [x] Scope conversation queries and bulk deletion by local user ID.
- [x] Configure Drift Web worker/WASM paths.

The Drift database continues to use integer IDs. The shared chat repository contract now exposes conversation IDs as strings so it can support remote UUIDs without changing the local database schema.

## Milestone 8 — Backend Repository and Django CRUD Foundation

**Status: Completed for initial CRUD scope**

- [x] Establish `backends/` as the backend service parent.
- [x] Adopt `{technology}_{service}` directory naming.
- [x] Create `backends/django_chat/` and Django project package `config`.
- [x] Organize Django code under `apps/`.
- [x] Configure Django REST Framework.
- [x] Implement Conversation and Message models, serializers, admin registration, and CRUD APIs.
- [x] Define UUID primary keys and Message-to-Conversation cascade deletion.
- [x] Add chronological Message ordering and conversation/time index.
- [x] Manually test CRUD operations.

## Milestone 9 — Backend Identity, Authentication, Ownership, and Security Tests

**Status: Completed for development scope; production review deferred**

- [x] Define provider-independent `Account` and `AuthIdentity` identity architecture.
- [x] Use Django's built-in User model for local email/password credentials.
- [x] Implement the Django identity adapter using provider `django`.
- [x] Implement JWT login at `POST /api/auth/login/`.
- [x] Implement refresh endpoint at `POST /api/auth/refresh/`.
- [x] Include application `account_id` in JWT claims.
- [x] Migrate Conversation ownership to `Account`.
- [x] Enforce authenticated account ownership in Conversation APIs.
- [x] Enforce ownership in Message APIs through the parent conversation.
- [x] Add automated API/security tests.
- [x] Move Django `SECRET_KEY` to `.env` and ignore `.env` through Git.
- [x] Manually verify account A cannot read account B's conversation/message records.

**Backend test record:** `python manage.py test apps.chat.tests` passed 13 tests in the current development history. The explicit dotted test package path is used because running the broader `apps.chat` target triggered a test discovery import issue.

**Deferred:** production environment review, DEBUG/production split, production database, HTTPS deployment, logging/monitoring, and broader deployment controls. The local development environment intentionally continues with `DEBUG=True` and SQLite until the application integration is complete.

## Milestone 10 — Flutter Account Authentication and Remote Chat Integration

**Status: Core path implemented and manually verified; additional client hardening remains**

- [x] Add Dio as the HTTP client.
- [x] Add centralized `ApiClient` configuration.
- [x] Add `AuthRemoteDataSource` for login and refresh endpoints.
- [x] Add `flutter_secure_storage` token persistence.
- [x] Keep non-secret session metadata in SharedPreferences.
- [x] Add `RemoteAuthRepository` and integrate Account mode in `AuthCubit`.
- [x] Preserve Demo mode and its local repository.
- [x] Add an access-token interceptor for protected Dio requests.
- [x] Share the ApiClient between authentication and chat.
- [x] Add `RemoteChatDataSource` and `RemoteChatRepository`.
- [x] Select Drift for Demo users and Django for Account users.
- [x] Change the shared conversation ID type to `String` while retaining local Drift integer keys.
- [x] Retrieve the authenticated user's conversations from Django.
- [x] Retrieve messages for a conversation from Django.
- [x] Create/persist a user message through the Django API and reload messages.
- [x] Filter `SYSTEM` messages from the normal remote chat display.

**Manual verification on 26 November 2026:** Flutter Web Account login succeeded. Django logs confirmed conversation list retrieval, message retrieval, message creation (`201 Created`), and message reload. A manually changed `ASSISTANT` message was displayed as an assistant bubble.

**Flutter verification:** `flutter analyze` reported no issues. `flutter test test/features/chat/presentation/cubit/chat_cubit_test.dart` passed 5 tests.

**Remaining client work:** automatic access-token refresh, expired-session handling, additional remote repository tests, end-to-end test automation, and explicit verification of conversation create/reload behavior.

## Milestone 11 — Complete Non-AI Conversation Management

**Status: In progress — next development focus**

- [x] Retrieve the Account user's conversation list.
- [x] Retrieve messages for the selected/initialized conversation.
- [x] Persist and retrieve user messages.
- [x] Display `ASSISTANT` messages and hide `SYSTEM` messages.
- [ ] Verify remote new-conversation creation with a clean test account or explicit New Chat action.
- [ ] Build a conversation history UI.
- [ ] Allow users to switch between existing conversations.
- [ ] Implement and expose single-conversation deletion in the Account UI.
- [ ] Implement and expose clear-all-conversations with confirmation.
- [ ] Verify conversation and message restoration after a full browser reload.
- [ ] Add remote repository tests and broader client integration tests.
- [ ] Check behavior for an account with zero conversations and after deleting the active conversation.

The current Account chat page can load remote data, but conversation history selection and deletion UI are not complete. Do not treat this milestone as finished until these flows are manually and automatically verified.

## Milestone 12 — Assistant Response Generation

**Status: Not started — intentionally deferred**

- [ ] Decide on the first AI provider after the non-AI chat lifecycle is complete.
- [ ] Define an assistant service/provider abstraction on the backend.
- [ ] Define how conversation history and `SYSTEM` instructions are assembled.
- [ ] Generate an assistant response after a user message is stored.
- [ ] Persist the generated response with role `ASSISTANT`.
- [ ] Return or retrieve the assistant response in Flutter.
- [ ] Handle provider errors, timeouts, retries, and cancellation.
- [ ] Consider streaming after the basic request/response flow works.
- [ ] Add tests for provider adapters and assistant orchestration.

The `ASSISTANT` role currently identifies a message as an assistant response; it does not generate one. A manual assistant message entered through Django Admin was used to verify Flutter's display behavior.

## Milestone 13 — Dynamic UI with A2UI

**Status: Planned**

- [ ] Define the AI-to-A2UI response contract.
- [ ] Represent structured A2UI content in the chat message model.
- [ ] Render A2UI surfaces inside the conversation.
- [ ] Support component actions and events.
- [ ] Handle component event responses.
- [ ] Add reusable healthcare components.
- [ ] Test dynamic rendering and interactions.

Potential components include DoctorCard, AppointmentCard, AvailabilitySelector, AppointmentConfirmation, and PatientInformationCard.

## Milestone 14 — Healthcare Workflows

**Status: Planned**

- [ ] Define doctor data models and services.
- [ ] Implement doctor discovery and details.
- [ ] Define appointment data models.
- [ ] Implement appointment availability.
- [ ] Implement appointment booking and confirmation.
- [ ] Implement appointment management.
- [ ] Implement patient profile.
- [ ] Add business logic and tests.

Initial implementations may use simulated data. Real patient data must not be introduced without appropriate privacy and security controls.

## Milestone 15 — Quality and Production Readiness

**Status: Planned**

- [ ] Review application and backend architecture.
- [ ] Expand unit, widget, API, and end-to-end test coverage.
- [ ] Review performance and accessibility.
- [ ] Complete application security and privacy review.
- [ ] Configure production secrets, database, CORS, hosts, and HTTPS.
- [ ] Add logging, monitoring, backups, and error reporting.
- [ ] Prepare release configuration.
- [ ] Test supported Android, iOS, and web targets.
- [ ] Conduct healthcare safety and regulatory review appropriate to the intended deployment.

## Development Principles

1. Keep the application working as development progresses.
2. Complete and verify foundational work before adding complexity.
3. Finish the non-AI conversation lifecycle before integrating AI.
4. Keep UI, state management, data access, and backend responsibilities separate.
5. Prefer Cubit for straightforward Flutter feature state management.
6. Keep the backend a modular monolith until a separate service is justified.
7. Keep AI integration independent of healthcare business rules.
8. Distinguish manual verification from automated test coverage.
9. Avoid abstractions before they provide practical value.
10. Treat healthcare information as sensitive.

## Current Development Position

Milestones 1–9 are complete for their documented development scope. Milestone 10's core Account authentication and remote chat API path has been implemented and manually verified. The current task is **Milestone 11 — Complete Non-AI Conversation Management**. AI provider selection and response generation are deferred until this milestone is complete.
