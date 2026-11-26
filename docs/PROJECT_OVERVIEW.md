# MedChat — Project Overview

**Last updated:** 26 November 2026

## 1. Introduction

MedChat is a healthcare assistant prototype built around a conversational experience. The client is developed with Flutter, and the backend is a Django REST Framework application. The longer-term product direction combines conversational assistance with structured interactive experiences through A2UI (Agent-to-UI).

The current implementation has completed the first authenticated Flutter-to-Django chat flow. Demo users continue to use local Drift persistence; Account users authenticate against Django and use remote conversation and message APIs. The application does not yet generate assistant responses automatically.

## 2. Vision

To create a conversational healthcare assistant that makes healthcare information and services easier to access through a natural and interactive user experience.

The longer-term direction is to combine conversational AI with structured healthcare workflows, allowing users to move from asking questions to taking relevant actions without navigating multiple disconnected screens.

## 3. Objectives

1. **Conversational healthcare assistance** — provide a natural interface for general healthcare-related questions.
2. **Interactive experiences** — explore structured UI components within conversations.
3. **Doctor discovery** — help users discover doctors and understand their specialties and services.
4. **Appointment management** — support appointment availability, booking, and management.
5. **Modular architecture** — separate client concerns, chat data management, AI integration, and healthcare business logic.
6. **Incremental development** — establish and verify working foundations before adding remote services and infrastructure complexity.

## 4. Target Users

The intended users are people who want a more accessible and conversational way to explore general healthcare information and healthcare services. Potential user groups include people looking for general health information, searching for doctors or medical specialties, exploring appointment availability, or managing healthcare appointments. These are intended user groups, not the result of validated market research.

## 5. Core Product Experience

The intended future journey is:

```text
User opens MedChat
        |
        v
Signs in
        |
        v
Starts or resumes a conversation
        |
        v
Asks a healthcare-related question
        |
        v
Backend loads conversation context
        |
        v
AI processes the request
        |
        v
Assistant responds
        |
        v
Relevant interactive UI may appear
        |
        v
User completes a healthcare workflow
```

Only the authentication and persisted chat foundation are currently implemented. Account users can send messages to Django and retrieve stored messages. No service currently generates an assistant response automatically. During development, an `ASSISTANT` message can be inserted manually in Django Admin to verify that Flutter displays it correctly.

## 6. Current Features and Status

### 6.1 Flutter Authentication

**Implemented:**
- Login screen with Demo and Account mode selection.
- Demo sign-in through `AuthCubit` and `DemoAuthRepository` using the local demo credentials.
- Remote Account sign-in through `RemoteAuthRepository` and the Django `/api/auth/login/` endpoint.
- Session metadata stored using SharedPreferences.
- JWT access and refresh tokens stored using `flutter_secure_storage`.
- Startup session restoration and logout.
- Dio client configured to attach the stored access token to protected API requests.

**Not implemented or incomplete:**
- Registration and password-reset UI/API.
- Automatic access-token refresh and expired-session recovery in the Flutter client. Django exposes a refresh endpoint, but client-side refresh handling remains future work.

The backend authenticates against Django's built-in User model. A separate application-level `Account` is associated with that user through an `AuthIdentity` with provider `django`. The account/identity mapping is created on first successful login when it does not yet exist.

### 6.2 Flutter Chat and Local Persistence

**Implemented:**
- Chat interface, message input, message bubbles, and message list.
- Cubit-based chat state management.
- `ChatRepository` abstraction and `DriftChatRepository`.
- Local conversation and message persistence using Drift.
- Local conversation queries scoped by local user ID.
- Demo sample data and demo-only reset operation.
- Demo users continue to use Drift.

The local Drift schema retains integer primary keys. The shared chat domain uses string conversation IDs; the Drift repository converts local integer IDs to strings at the repository boundary.

### 6.3 Flutter/Django Chat Integration

**Implemented and manually exercised:**
- `ApiClient` centralizes Dio configuration and adds the JWT bearer token to protected requests.
- `RemoteChatDataSource` calls the Django conversation and message endpoints.
- `RemoteChatRepository` maps Django JSON into `ConversationSummary` and `ChatMessage` domain models.
- Account users select the remote repository; Demo users select Drift.
- Retrieve account conversations.
- Retrieve messages for a conversation.
- Create/persist user messages through the nested message endpoint.
- Reload the message list after a user message is created.
- Map `USER` and `ASSISTANT` roles to visible message bubbles.
- Filter `SYSTEM` role messages from the normal chat UI.

**Still to complete or explicitly verify:**
- Remote new-conversation creation in a clean test case.
- Conversation history UI and switching between conversations.
- Conversation deletion and clear-all actions for Account users.
- Persistence restoration after a full browser reload.
- Remote repository tests and broader Flutter/Django integration tests.
- Offline behavior and local/remote synchronization.

The current Account chat page opens a conversation selected during initialization; a conversation history/switching interface is not yet complete. The New Chat action exists, but its remote creation behavior still needs explicit verification.

### 6.4 Django Backend

**Implemented:**
- Django project under `backends/django_chat/`, with project package `config`.
- `apps.accounts` contains `Account` and `AuthIdentity`.
- Django built-in User model is used for email/password credentials.
- Login and refresh endpoints use Django REST Framework and SimpleJWT.
- JWT claims carry the application `account_id`.
- `get_account_for_django_user()` resolves or creates the Account/AuthIdentity mapping.
- `apps.chat` contains Conversation and Message models and their REST APIs.
- Conversation and Message endpoints are scoped to the authenticated account.
- Automated chat API security tests have been added.
- Django `SECRET_KEY` is loaded from `.env`, and `.env` is ignored by Git.

**Current development configuration:** Django uses SQLite and `DEBUG=True`. Production security review and deployment hardening are intentionally deferred until the mobile/web-to-backend workflow is complete.

### 6.5 Message Roles

Messages use three roles:

| Role | Meaning | Normal Flutter chat UI |
|---|---|---|
| `USER` | Human user's message | Visible as a user bubble |
| `ASSISTANT` | Assistant response (or manually entered response during testing) | Visible as an assistant bubble |
| `SYSTEM` | Internal instruction or context for backend/AI processing | Hidden |

The role is metadata that identifies the speaker. Setting a message role to `ASSISTANT` does not cause a response to be generated. Automatic generation has not been implemented.

### 6.6 A2UI and Reusable Components

**Implemented:**
- `a2ui_core` and `a2ui_flutter` integration.
- Standard A2UI catalog and rendering exploration.
- Native Flutter `DoctorCard` component.
- Widgetbook demonstrations for A2UI Text, Button, and Card, plus DoctorCard.

**Not implemented:**
- End-to-end AI-generated A2UI messages rendered inside the live chat workflow.

### 6.7 Doctor Discovery, Appointments, and Patient Profile

A native `DoctorCard` component exists as a reusable UI example. Doctor search, doctor details, appointment availability and booking, appointment management, and patient profile services are not implemented.

## 7. Technology Overview

| Area | Technology | Current responsibility |
|---|---|---|
| Frontend | Flutter / Dart | Application UI and client |
| Navigation | GoRouter | Client navigation |
| State management | `flutter_bloc` / Cubit | Client feature state |
| HTTP | Dio | HTTP requests and authentication interceptor |
| Client token storage | `flutter_secure_storage` | JWT access and refresh tokens |
| Local database | Drift / SQLite | Demo conversation and message persistence |
| Session and preferences | SharedPreferences | Non-secret session metadata and preferences |
| Interactive UI | A2UI | Structured UI experimentation |
| Component development | Widgetbook | Component development and visual inspection |
| Backend | Django / Django REST Framework | Authentication and chat REST APIs |
| Token authentication | SimpleJWT | JWT access/refresh handling |
| Backend ORM | Django ORM | Account, Conversation, and Message persistence |

## 8. Current Development Scope

The current scope includes:
- Flutter application structure, routing, theme, and demo authentication.
- Remote Account authentication against Django.
- Authenticated remote conversation and message operations for Account users.
- Local Drift-based chat for Demo users.
- Django account identity mapping and account-scoped chat APIs.
- A separate Widgetbook environment and A2UI component exploration.

The immediate work is to finish non-AI chat management: conversation creation, history, switching, deletion, and persistence verification. AI response generation is deliberately deferred until the basic chat lifecycle is complete.

## 9. Development Approach

The project follows an incremental approach:
- Build and verify a working foundation first.
- Finish non-AI chat persistence and management before integrating AI.
- Keep frontend, backend, AI, and healthcare business responsibilities explicit.
- Start with one Django modular monolith; introduce another backend service only when a concrete operational or architectural need justifies it.
- Keep UI, state management, and data access responsibilities distinct.
- Distinguish manual verification from automated test coverage.

See [ARCHITECTURE.md](ARCHITECTURE.md), [Backend Architecture](backends/ARCHITECTURE.md), and [DEVELOPMENT_ROADMAP.md](DEVELOPMENT_ROADMAP.md).

## 10. Healthcare Safety and Limitations

MedChat is a prototype, not a medical device, clinical service, or replacement for qualified healthcare professionals. It must not claim to provide definitive diagnoses or encourage users to ignore urgent symptoms. Emergency situations should be directed to appropriate emergency medical services.

The current sample chat content and manually entered assistant messages are demonstration data and must not be interpreted as clinical guidance. Do not use real patient data with the current prototype. A production implementation will require appropriate privacy, security, access control, clinical safety, and regulatory review.

## 11. Project Status and Verification

As of 26 November 2026:
- Remote Account login from Flutter Web has been manually verified.
- Authenticated conversation retrieval, message retrieval, and user-message creation have been manually verified through Django request logs.
- Manual insertion of an `ASSISTANT` role message in Django Admin has been verified to display as an assistant bubble in Flutter.
- `flutter analyze` completed with no issues after the integration changes.
- `flutter test test/features/chat/presentation/cubit/chat_cubit_test.dart` passed all 5 tests.
- `python manage.py test apps.chat.tests` previously passed 13 backend API/security tests.

Manual integration logs are not a substitute for automated end-to-end tests. Conversation creation, switching, deletion, and browser-reload restoration still require explicit verification.
