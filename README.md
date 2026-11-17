# MedChat

**AI-Powered Healthcare Assistant**

MedChat is a conversational healthcare application built with Flutter. It combines on-device AI, Generative UI (GenUI), and shadcn-inspired components to create an interactive healthcare experience.

The goal is to demonstrate how AI can go beyond answering questions and become an interactive assistant capable of helping patients discover healthcare services, find doctors, and book appointments through natural conversation.

## 1. Project Vision

Traditional chat applications primarily communicate through text and static messages.

MedChat explores a different approach: **a conversation that can dynamically transform into an interactive application interface.**

Instead of simply responding with:

> You can book an appointment with Dr. Smith tomorrow at 10 AM.

MedChat could display an interactive appointment interface containing:

- Doctor profiles and specializations.
- Available appointment dates.
- Time-slot selection.
- Booking confirmation.
- Appointment management.

Users can complete these activities without leaving the conversation.

The application should feel like talking to a healthcare assistant rather than navigating a collection of conventional application screens.

## 2. Main Objectives

The initial objectives are:

1. Explore on-device AI integration in Flutter using Google's Gemma models.
2. Implement Generative UI (GenUI) to dynamically display interactive components based on conversational context.
3. Explore shadcn-inspired UI components for a consistent and customizable design system.
4. Build a conversational appointment-booking workflow.
5. Establish a clean, maintainable, and extensible Flutter architecture.
6. Demonstrate how AI, dynamic interfaces, and traditional application business logic can work together.

## 3. Technology Stack

| Technology | Responsibility                                    |
| ---------- | ------------------------------------------------- |
| Flutter    | Cross-platform application framework              |
| Dart       | Application programming language                  |
| Gemma 4    | AI language model and conversational intelligence |
| GenUI      | Dynamic user interface generation                 |
| shadcn_ui  | Reusable UI components and styling foundation     |

### Technology considerations

**Flutter**

The foundation of the entire application. All user interfaces, interactions, and application workflows will be implemented using Flutter.

**Gemma 4**

The AI engine responsible for understanding user requests, maintaining conversational context, and identifying the appropriate actions.

The initial focus is on exploring smaller Gemma models suitable for local or on-device inference.

**GenUI**

The mechanism for transforming conversational intent into interactive user interfaces.

For example, when a user wants to book an appointment, GenUI should be able to present doctor-selection cards, date pickers, available time slots, and confirmation interfaces.

**shadcn_ui**

The component foundation for building consistent and customizable interfaces.

The intention is to maintain control over the application's visual identity rather than relying entirely on predefined component designs.

## 4. Core Features

The initial application will focus on the following capabilities.

### 4.1 AI Conversation

- Natural language conversations.
- Healthcare-related general information.
- Clinic information and available services.
- Context-aware responses.
- Conversational navigation.

### 4.2 Doctor Discovery

- Browse available doctors.
- Search by medical specialization.
- View doctor profiles.
- Explore available appointment schedules.

### 4.3 Appointment Booking

- Request an appointment through conversation.
- Select a doctor.
- Choose an appointment date.
- Select an available time slot.
- Confirm the appointment.
- Display booking confirmation.

### 4.4 Appointment Management

- View upcoming appointments.
- Review appointment details.
- Reschedule appointments.
- Cancel appointments.

### 4.5 Patient Profile

- Basic patient information.
- Appointment history.
- Personal preferences.

## 5. How MedChat Should Work

The fundamental interaction model is conversational.

Example:

**Patient:**
I have been experiencing headaches and would like to see a doctor tomorrow.

**MedChat:**
I can help you find an appropriate doctor. Would you like to see a general practitioner or a neurologist?

**Patient:**
A general practitioner is fine.

**MedChat:**
Here are some available doctors.

_GenUI displays doctor cards._

**Patient:**
I'd like to book Dr. Smith.

**MedChat:**
Here are the available appointment times for tomorrow.

_GenUI displays an interactive date and time selection interface._

**Patient:**
10 AM, please.

**MedChat:**
Please confirm your appointment.

_GenUI displays a booking confirmation card._

**Patient:**
Confirm.

**MedChat:**
Your appointment has been successfully booked!

This example illustrates the central idea: the conversation drives the interface and the interface enables the user to complete real application workflows.

## 6. Architecture

MedChat follows **Feature-First folder organization combined with Clean Architecture**.

The goal is to keep features independent, responsibilities clearly separated, and the application maintainable as it grows.

### Folder Organization

```text
lib/
├── app/
│   ├── app.dart
│   ├── router.dart
│   └── di/
│
├── core/
│   ├── ai/
│   ├── genui/
│   ├── theme/
│   ├── widgets/
│   ├── utils/
│   └── errors/
│
├── features/
│   ├── chat/
│   │   ├── data/
│   │   ├── domain/
│   │   └── presentation/
│   ├── doctors/
│   │   ├── data/
│   │   ├── domain/
│   │   └── presentation/
│   ├── appointments/
│   │   ├── data/
│   │   ├── domain/
│   │   └── presentation/
│   └── patient/
│       ├── data/
│       ├── domain/
│       └── presentation/
│
└── main.dart
```

### Clean Architecture Layers

**Presentation**

- Pages and screens.
- Feature-specific widgets.
- State management and UI controllers.
- User interaction handling.

**Domain**

- Business entities.
- Repository contracts.
- Use cases.
- Business rules and validation.

**Data**

- Data models and serialization.
- Local and remote data sources.
- Repository implementations.
- Data mapping.

### Architectural Rules

1. Each feature owns its presentation, domain, and data layers.
2. Domain must remain independent of Flutter and external implementation details.
3. Presentation depends on domain abstractions, not data implementations.
4. Data implements repository contracts defined in domain.
5. Shared components and cross-feature infrastructure belong in `core`.
6. Features should interact through clearly defined interfaces.
7. AI model integration must be independent of healthcare business rules.
8. GenUI rendering must be independent of the AI model implementation.
9. Avoid unnecessary abstractions; introduce them when they provide meaningful separation or flexibility.

### Dependency Direction

```text
Presentation ──────┐
                   ▼
                 Domain
                   ▲
                   │
Data ──────────────┘
```

The domain layer is the center of the architecture. Data implements its contracts, while presentation uses its business capabilities.

### Architectural Philosophy

Prefer clear responsibilities, explicit dependencies, and cohesive features over excessive abstraction.

The objective is to make individual features understandable, testable, and independently maintainable.

## 7. Development Roadmap

The project will be developed incrementally.

### Phase 1 — Foundation

- [ ] Create Flutter project structure.
- [ ] Establish application design system.
- [ ] Explore and integrate shadcn_ui.
- [ ] Build the basic chat interface.
- [ ] Establish feature-based architecture.

### Phase 2 — AI Integration

- [ ] Explore Gemma 4 model options.
- [ ] Investigate Flutter-compatible on-device inference.
- [ ] Integrate the selected Gemma model.
- [ ] Implement conversation management.
- [ ] Explore structured AI responses and tool interactions.

### Phase 3 — Generative UI

- [ ] Explore GenUI integration.
- [ ] Establish a component registry.
- [ ] Implement dynamic component rendering.
- [ ] Connect conversational intent to UI generation.
- [ ] Build reusable interactive healthcare components.

### Phase 4 — Healthcare Workflows

- [ ] Implement doctor discovery.
- [ ] Implement appointment availability.
- [ ] Implement appointment booking.
- [ ] Implement booking confirmation.
- [ ] Implement appointment management.

### Phase 5 — Refinement

- [ ] Improve conversational experience.
- [ ] Optimize AI performance.
- [ ] Improve UI responsiveness.
- [ ] Test different device capabilities.
- [ ] Document architecture and implementation decisions.

## 8. Initial Scope and Constraints

This is initially a demonstration project, not a production healthcare platform.

To keep development manageable:

- Start with simulated clinic, doctor, and appointment data.
- Focus on demonstrating the complete conversational experience.
- Prioritize local AI inference where practical.
- Avoid unnecessary backend complexity during the initial experiments.
- Keep the architecture ready for future API and backend integration.

Medical safety is important. MedChat is intended to provide general healthcare information and help patients navigate healthcare services. It is not a replacement for professional medical advice, diagnosis, or emergency services.

Patient data and sensitive medical information should not be exposed unnecessarily to AI models or external services.

## 9. Long-Term Possibilities

Once the initial demonstration works, MedChat could evolve to support:

- Integration with real clinic and hospital systems.
- Multiple healthcare providers.
- Patient registration and authentication.
- Medical appointment notifications.
- Multimodal interaction, including voice and images.
- Local-first AI experiences.
- More sophisticated AI-driven workflows.
- Additional dynamically generated healthcare interfaces.

These are future possibilities, not requirements for the initial version.

## 10. Project Philosophy

MedChat is an exploration of how AI can change the way people interact with applications.

The objective is not simply to put an AI chatbot inside a Flutter application.

It is to build an application where:

- Conversation becomes the primary interaction.
- AI understands user intentions.
- GenUI transforms intentions into interactive interfaces.
- Reusable Flutter components provide consistent experiences.
- Traditional business logic ensures reliable operations.

**The ultimate goal is to demonstrate that an AI-powered application can be conversational, dynamic, and functional at the same time.**

---

**Project:** MedChat  
**Repository:** `med-chat`  
**Platform:** Flutter  
**Status:** Initial development / Exploration
