# MedChat — Project Overview

## 1. Introduction

MedChat is an AI-powered healthcare assistant prototype. The client is built with Flutter, and the repository now includes a Django REST Framework backend foundation. The product explores a conversational approach to healthcare assistance, with the longer-term goal of combining natural-language interaction and structured UI components through A2UI (Agent-to-UI).

The project is in active prototype development. The Flutter application currently provides demo authentication, local chat persistence, and A2UI experimentation. The Django backend currently provides Conversation and Message CRUD APIs. The frontend is not yet connected to that backend.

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

The intended users are people who want a more accessible and conversational way to explore general healthcare information and healthcare services.

Potential user groups include people looking for general health information, searching for doctors or medical specialties, exploring appointment availability, or managing healthcare appointments. These are intended user groups, not the result of validated market research.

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

Only parts of this journey are implemented. The Flutter chat currently persists conversations and messages locally. The Django backend separately exposes remote Conversation and Message CRUD APIs. There is no remote authentication, no server-side ownership enforcement, no Flutter/backend integration, and no AI response generation yet.

## 6. Current Features and Status

### 6.1 Flutter Authentication

**Implemented:**
- Login screen with explicit Demo and Account mode selection.
- Demo sign-in through `AuthCubit` and `DemoAuthRepository`.
- Session details stored using SharedPreferences.
- Session restoration when the application starts.
- Logout clears the stored demo session.

**Not implemented:**
- Remote account authentication.
- Registration, password reset, token refresh, or backend authorization.

The Account option is currently a UI placeholder. It should not be presented as working remote authentication.

### 6.2 Flutter Chat and Local Persistence

**Implemented:**
- Chat interface, message input, message bubbles, and message list.
- Cubit-based chat state management.
- `ChatRepository` abstraction and `DriftChatRepository`.
- Local storage of conversations and messages in Drift.
- Conversation queries scoped by local user ID.
- Creation of new conversations and loading of messages.
- Demo sample data initialization and reset operation.

**Not implemented:**
- AI response generation.
- Remote conversation storage or synchronization from Flutter.
- Production-grade account isolation and authorization.

The current demo uses a stable demo user ID. The database's `userId` field provides local ownership scoping; it is not a substitute for backend authorization.

### 6.3 Django Backend

**Implemented:**
- Backend service under `backends/django_chat/` using Django and Django REST Framework.
- Django project configuration package `config`.
- Chat application under `apps/chat/`.
- `Conversation` and `Message` models using UUID primary keys.
- A `Message` foreign key to `Conversation`, with cascade deletion.
- Model serializers and API views.
- Conversation list/create and detail endpoints.
- Nested message list/create endpoint and message detail endpoint.
- Manual `curl` verification of CRUD operations for both resources.

**Not implemented:**
- Authentication and permission enforcement.
- Filtering all API operations by authenticated conversation owner.
- Automated backend API tests.
- API integration with the Flutter application.
- Production deployment and hardening.

The current API accepts `external_user_id` in conversation creation for development. This field is not proof of identity. Before production use, the backend must authenticate the request, derive the trusted user identity from verified credentials, and enforce ownership on every conversation and message operation.

### 6.4 A2UI and Reusable Components

**Implemented:**
- `a2ui_core` and `a2ui_flutter` integration.
- Standard A2UI catalog and rendering exploration.
- A native Flutter `DoctorCard`.
- Widgetbook demonstrations for A2UI Text, Button, and Card, plus DoctorCard.

**Not implemented:**
- End-to-end AI-generated A2UI messages rendered inside the live chat workflow.

### 6.5 Doctor Discovery, Appointments, and Patient Profile

A native `DoctorCard` component exists as a reusable UI example. Doctor search, doctor details, appointment availability and booking, appointment management, and patient profile services are not implemented.

## 7. Technology Overview

| Area | Technology | Current responsibility |
|---|---|---|
| Frontend | Flutter / Dart | Application UI and client |
| Navigation | GoRouter | Client navigation |
| State management | `flutter_bloc` / Cubit | Client feature state |
| Local database | Drift / SQLite | Local conversation and message persistence |
| Session and preferences | SharedPreferences | Demo session and lightweight preferences |
| Interactive UI exploration | A2UI | Structured UI experimentation |
| Component development | Widgetbook | Component development and visual inspection |
| Backend | Django / Django REST Framework | Conversation and Message REST APIs |
| Backend ORM | Django ORM | Backend data models and persistence |

The authentication provider, production database configuration, and AI provider have not yet been selected as implemented integrations.

## 8. Current Development Scope

The current scope includes:
- Flutter application structure, routing, theme, demo authentication, and local chat persistence.
- A separate Widgetbook environment and A2UI component exploration.
- A Django backend foundation with manually verified Conversation and Message CRUD APIs.

Future scope includes server-side authentication and authorization, automated backend tests, Flutter/backend integration, local/remote synchronization, AI-powered responses, dynamic A2UI rendering, doctor discovery, appointment workflows, and patient profile functionality.

## 9. Development Approach

The project follows an incremental approach:
- Build and verify a working foundation first.
- Keep frontend, backend, AI, and healthcare business responsibilities explicit.
- Start with one Django modular monolith; introduce another backend service only when a concrete operational or architectural need justifies it.
- Keep UI, state management, and data access responsibilities distinct.
- Introduce abstractions when they provide practical value.
- Test important behavior throughout development and record whether verification was manual or automated.

See [ARCHITECTURE.md](ARCHITECTURE.md), [Backend Architecture](backends/ARCHITECTURE.md), and [DEVELOPMENT_ROADMAP.md](DEVELOPMENT_ROADMAP.md).

## 10. Healthcare Safety and Limitations

MedChat is a prototype, not a medical device, clinical service, or replacement for qualified healthcare professionals. It must not claim to provide definitive diagnoses or encourage users to ignore urgent symptoms. Emergency situations should be directed to appropriate emergency medical services.

The current sample chat content is demonstration data and must not be interpreted as clinical guidance. Do not use real patient data with the current prototype. A production implementation will require appropriate privacy, security, access control, clinical safety, and regulatory review.

## 11. Project Status

The Flutter foundation, demo authentication, local chat persistence, A2UI exploration, and Widgetbook environment are implemented. The Django backend now has manually tested Conversation and Message CRUD APIs. The two sides are not integrated yet.

On 25 November 2026, the developer reported that Flutter analysis completed without issues and all 16 Flutter tests passed. Backend CRUD behavior was manually tested with `curl`; automated backend tests remain outstanding.
