# MedChat — Project Overview

## 1. Introduction

MedChat is an AI-powered healthcare assistant prototype built with Flutter. It explores a conversational approach to healthcare assistance, where users can ask questions in natural language and, in future iterations, receive relevant information and interactive experiences within the conversation.

The project also explores **A2UI (Agent-to-UI)** for presenting structured UI components, such as doctor information cards and appointment interfaces, alongside conversational content.

MedChat is an early-stage prototype. Its current implementation establishes the application foundation, demo authentication, local chat persistence, reusable UI components, and A2UI experimentation. Remote authentication, AI responses, and healthcare workflows remain future work.

## 2. Vision

To create a conversational healthcare assistant that makes healthcare information and services easier to access through a natural and interactive user experience.

The longer-term direction is to combine conversational AI with structured healthcare workflows, allowing users to move from asking questions to taking relevant actions without navigating multiple disconnected screens.

## 3. Objectives

1. **Conversational healthcare assistance** — provide a natural interface for general healthcare-related questions.
2. **Interactive experiences** — explore structured UI components within conversations.
3. **Doctor discovery** — help users discover doctors and understand their specialties and services.
4. **Appointment management** — support appointment availability, booking, and management.
5. **Modular architecture** — separate authentication, conversation management, AI integration, and healthcare business logic.
6. **Incremental development** — establish and verify a working local prototype before adding remote services and infrastructure complexity.

## 4. Target Users

The intended users are people who want a more accessible and conversational way to explore general healthcare information and healthcare services.

Potential user groups include people looking for general health information, searching for doctors or medical specialties, exploring appointment availability, or managing healthcare appointments. These are intended user groups, not the result of validated market research.

## 5. Core Product Experience

The primary interaction model is a chat interface. The intended future journey is:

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
AI processes the request
        |
        v
Assistant responds
        |
        v
Relevant interactive UI may appear
        |
        v
User explores available actions
        |
        v
User completes a healthcare workflow
```

The complete AI-driven journey is not yet implemented. The current chat supports local conversations and message persistence, but does not generate AI responses.

## 6. Current Features and Status

### 6.1 Authentication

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

### 6.2 Chat and Local Persistence

**Implemented:**
- Chat interface, message input, message bubbles, and message list.
- Cubit-based chat state management.
- `ChatRepository` abstraction and `DriftChatRepository`.
- Local storage of conversations and messages in Drift.
- Conversation queries scoped by user ID.
- Creation of new conversations.
- Loading of the most recently updated conversation.
- Updating conversation timestamps when messages are added.
- Demo sample data initialization and reset operation.

**Not implemented:**
- AI response generation.
- Remote conversation storage or synchronization.
- A full conversation-history selection interface.
- Production-grade account isolation and authorization.

The current demo uses a stable demo user ID. The database's `userId` field provides local ownership scoping; it is not a substitute for backend authorization.

### 6.3 A2UI and Reusable Components

**Implemented:**
- `a2ui_core` and `a2ui_flutter` integration.
- Standard A2UI catalog and rendering exploration.
- A native Flutter `DoctorCard`.
- Widgetbook demonstrations for A2UI Text, Button, and Card, plus DoctorCard.

**Not implemented:**
- End-to-end AI-generated A2UI messages rendered inside the live chat workflow.

### 6.4 Doctor Discovery

A native `DoctorCard` component exists as a reusable UI example. Doctor search, doctor details, and real doctor data are not implemented.

### 6.5 Appointment Management

Appointment availability, booking, confirmation, and management are future features.

### 6.6 Patient Profile

A patient profile and associated data management are future features.

## 7. Technology Overview

| Area | Technology |
|---|---|
| Application | Flutter / Dart |
| Navigation | GoRouter |
| State management | `flutter_bloc` / Cubit |
| Local database | Drift / SQLite |
| Session and preferences | SharedPreferences |
| Interactive UI exploration | A2UI |
| Component development | Widgetbook |
| UI foundation | Material 3, `shadcn_flutter` |

A remote backend and AI provider have not yet been selected as implemented dependencies.

## 8. Current Development Scope

The current prototype focuses on:
- Flutter application structure, routing, and theme.
- Demo authentication and local session restoration.
- Chat UI and Cubit state management.
- Local conversation and message persistence.
- User-scoped local conversation queries.
- A2UI integration and reusable component exploration.
- Widgetbook as a separate component development environment.

Future scope includes remote authentication, AI-powered responses, remote synchronization, dynamic A2UI rendering, doctor discovery, appointment workflows, and patient profile functionality.

## 9. Development Approach

The project follows an incremental approach:
- Build and verify a working foundation first.
- Keep UI, state management, and data access responsibilities distinct.
- Introduce abstractions when they provide practical value.
- Use Widgetbook for visual inspection of reusable components.
- Test important behavior throughout development.
- Avoid premature backend complexity.
- Keep AI integration independent of healthcare business rules.

See [ARCHITECTURE.md](ARCHITECTURE.md) for technical design and [DEVELOPMENT_ROADMAP.md](DEVELOPMENT_ROADMAP.md) for implementation milestones.

## 10. Healthcare Safety and Limitations

MedChat is a prototype, not a medical device, clinical service, or replacement for qualified healthcare professionals. It must not claim to provide definitive diagnoses or encourage users to ignore urgent symptoms. Emergency situations should be directed to appropriate emergency medical services.

The current sample chat content is demonstration data and must not be interpreted as clinical guidance. The prototype should not be used with real patient data. A production implementation will require appropriate privacy, security, access control, clinical safety, and regulatory review.

## 11. Project Status

The Flutter foundation, demo authentication, local chat persistence, A2UI exploration, and Widgetbook environment have been implemented. On 25 November 2026, the developer reported that `flutter analyze` completed without issues and all 16 tests passed.

The next development stage is remote backend planning and integration, beginning with explicit API and authentication contracts. AI integration and healthcare workflows will follow as separate workstreams.
