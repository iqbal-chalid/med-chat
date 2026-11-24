# MedChat — Project Overview

## 1. Introduction

MedChat is an AI-powered healthcare assistant prototype built with Flutter.

The project explores a conversational approach to healthcare assistance, where users can interact with an AI assistant through natural language and receive relevant information and interactive experiences directly within the conversation.

Rather than limiting the experience to text-based responses, MedChat explores the use of **A2UI (Agent-to-User Interface)** to present structured and interactive UI components when appropriate.

Examples include doctor information cards, appointment availability, and appointment booking interfaces.

MedChat is currently an early-stage prototype. Its initial focus is establishing the application foundation, conversational experience, reusable UI components, and AI integration approach.

## 2. Vision

To create a conversational healthcare assistant that makes healthcare information and services easier to access through a natural and interactive user experience.

The long-term vision is to combine conversational AI with structured healthcare workflows, allowing users to move from asking questions to taking relevant actions without navigating multiple disconnected screens.

## 3. Objectives

The main objectives are:

1. **Conversational healthcare assistance** — provide a natural interface for users to ask general healthcare-related questions.
2. **Interactive experiences** — explore dynamically presented UI components within conversations.
3. **Doctor discovery** — help users discover doctors and understand their specialties and available services.
4. **Appointment management** — support appointment availability, booking, and management.
5. **Modular architecture** — separate conversation management, AI integration, and healthcare business logic.
6. **Incremental development** — establish a working prototype before introducing unnecessary backend and infrastructure complexity.

## 4. Target Users

The initial target users are people who want a more accessible and conversational way to explore general healthcare information and healthcare services.

Potential user groups include:

- People looking for general health information.
- People searching for doctors or medical specialties.
- People exploring appointment availability.
- People who want to manage their healthcare appointments.

These are intended user groups, not evidence of a validated market or completed user research.

## 5. Core Product Experience

The primary interaction model is a chat interface.

A typical future user journey may look like this:

```text id="prj1"
User opens MedChat
        |
        v
Starts a conversation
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
Relevant interactive UI appears
        |
        v
User explores available actions
        |
        v
User completes a healthcare workflow
```

For example, a user might ask about finding a dermatologist. The assistant could respond with relevant information and display doctor cards that allow the user to explore available doctors.

This is an intended product experience. The complete AI-driven workflow has not yet been implemented.

## 6. Core Features

### 6.1 AI Chat

The chat interface is the primary entry point to MedChat.

Intended capabilities:

- Send and receive conversational messages.
- Maintain conversation context.
- Display assistant responses.
- Support interactive content within conversations.

Current status:

- Chat UI implemented.
- User message input and sending implemented.
- ChatCubit state management implemented.
- Initial sample messages displayed.
- Actual AI response generation not yet implemented.
- Conversation persistence not yet connected.

### 6.2 Interactive UI with A2UI

A2UI enables the application to render structured UI components associated with conversational responses.

Intended capabilities:

- Display structured information.
- Present interactive cards and controls.
- Support user interactions with dynamically rendered components.
- Connect UI actions to application workflows.

Current status:

- A2UI packages integrated.
- Standard component catalog integrated.
- A2UI rendering smoke-tested.
- Text, Button, and Card demonstrations created.
- Custom DoctorCard component implemented.
- Complete AI-generated A2UI workflow not yet implemented.

### 6.3 Doctor Discovery

Allow users to explore doctors and medical specialties.

Intended capabilities:

- Browse doctors.
- View doctor details.
- Explore medical specialties.
- Review relevant doctor information.

Current status:

- DoctorCard UI component implemented.
- Doctor discovery workflow not yet implemented.

### 6.4 Appointment Management

Allow users to explore appointment availability and manage appointments.

Intended capabilities:

- View available appointment times.
- Select an appointment.
- Confirm a booking.
- View and manage existing appointments.

Current status:

- Not yet implemented.

### 6.5 Patient Profile

Provide a place for users to manage relevant profile information.

Potential capabilities:

- View profile information.
- Manage basic personal details.
- Access relevant healthcare preferences.

Current status:

- Not yet implemented.

## 7. Technology Overview

| Area                  | Technology                              |
| --------------------- | --------------------------------------- |
| Application           | Flutter / Dart                          |
| Navigation            | GoRouter                                |
| State management      | flutter_bloc / Cubit                    |
| Local database        | Drift / SQLite                          |
| Preferences           | SharedPreferences                       |
| Interactive UI        | A2UI                                    |
| Component development | Widgetbook                              |
| UI foundation         | Material 3, shadcn_flutter              |
| AI integration        | Gemma / other suitable models (planned) |

The technology stack may evolve as implementation requirements become clearer.

## 8. Development Scope

MedChat is being developed incrementally.

### Current scope

The current prototype focuses on:

- Flutter application foundation.
- Application navigation and theme.
- Chat interface.
- Cubit-based chat state management.
- Local database foundation.
- Application preference storage.
- A2UI integration and component exploration.
- Widgetbook development environment.

### Future scope

Future development will explore:

- Chat persistence and conversation history.
- AI-powered responses.
- Dynamic A2UI rendering from AI responses.
- Doctor discovery.
- Appointment workflows.
- Patient profile.
- Backend integration.
- Authentication and secure patient data handling.

## 9. Development Approach

The project follows an incremental development approach.

The guiding principles are:

- Build a working foundation first.
- Keep features independently maintainable.
- Separate UI, state management, and data access.
- Introduce abstractions when they provide practical value.
- Use Widgetbook to inspect reusable UI components.
- Test important behavior throughout development.
- Avoid premature backend complexity.
- Keep AI integration independent of healthcare business rules.

See [ARCHITECTURE.md](ARCHITECTURE.md) for technical architecture and [DEVELOPMENT_ROADMAP.md](DEVELOPMENT_ROADMAP.md) for implementation milestones.

## 10. Healthcare Safety and Limitations

MedChat is a prototype and is not a medical device, clinical service, or replacement for qualified healthcare professionals.

The application is intended for general healthcare information and workflow demonstrations.

It must not:

- Claim to provide definitive medical diagnoses.
- Replace professional medical advice or treatment.
- Encourage users to ignore urgent symptoms.
- Present AI-generated information as guaranteed medical fact.

Emergency situations should be directed to appropriate emergency medical services.

Healthcare information is sensitive. The prototype should avoid real patient data. Any future production implementation must include appropriate privacy, security, access control, and data protection measures.

## 11. Project Status

MedChat is in early development.

The application foundation, initial chat experience, local infrastructure, A2UI integration, and Widgetbook development environment have been established.

The immediate development focus is connecting chat state management to persistent local storage through a repository layer.

AI integration and healthcare workflows will follow in later development milestones.

For detailed implementation progress, see [DEVELOPMENT_ROADMAP.md](DEVELOPMENT_ROADMAP.md).
