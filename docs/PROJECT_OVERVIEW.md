# Project Overview

## 1. What is MedChat?

MedChat is an AI-powered healthcare assistant concept. The central experience is a conversation: users ask questions or describe what they need, and the application can respond with text as well as relevant interactive UI.

For example, a conversation about finding a doctor could present doctor results, availability, and booking actions inside the chat experience instead of requiring the user to navigate through unrelated screens.

## 2. Product goals

- Make healthcare-related information and common clinic workflows easier to explore through conversation.
- Combine natural-language interaction with structured, interactive UI.
- Keep the experience focused and understandable.
- Explore on-device AI where practical.
- Keep the prototype small enough to develop and evaluate without building an unnecessary backend first.

## 3. Planned user-facing capabilities

### AI conversation

A chat interface for general healthcare information and assistance. The AI component should be treated as a conversational interface, not as a clinician.

### Doctor discovery

Users should be able to discover doctors and inspect relevant information, such as specialty and availability. Initial data may be simulated.

### Appointment booking

Users should be able to select an available appointment and review a booking before confirming it. Initial booking behavior may be simulated.

### Appointment management

Users should be able to view and manage their appointments in the prototype.

### Patient profile

A basic patient profile experience is planned. Use mock data until the product has an appropriate data and privacy design.

## 4. Conversational UI / GenUI concept

The interface should be able to present more than plain text. Depending on the conversation, it may show structured components such as:

- Doctor result cards.
- Availability options.
- Appointment summaries.
- Confirmation and management actions.

The AI should not directly own business rules. The application should validate user actions and business operations independently of generated content.

## 5. Initial scope and assumptions

- Use simulated clinic, doctor, and appointment data initially.
- Prefer local or on-device AI exploration where practical.
- Avoid adding backend infrastructure until the prototype requires it.
- Keep AI integration separate from domain and workflow logic.
- Treat this as a demonstration prototype, not a production healthcare platform.

## 6. Safety and privacy

- Provide general information only.
- Do not claim to diagnose conditions or replace professional medical advice.
- Do not position the app as an emergency service.
- For emergency situations, direct users to local emergency services or urgent professional care.
- Do not put real patient information into mock data, logs, screenshots, or source control.
- Design privacy, consent, security, and data-retention requirements before handling real patient data.

## 7. Success criteria for the prototype

The prototype should demonstrate that:

1. A user can interact with a chat-first application.
2. The application can present structured interactive UI in the conversation.
3. Doctor discovery and appointment flows can be demonstrated using mock data.
4. AI logic is not coupled to business rules or widget rendering.
5. The application remains understandable and testable as features are added.
