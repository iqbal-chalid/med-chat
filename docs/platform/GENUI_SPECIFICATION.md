# GENUI Specification

## Purpose

GENUI is MedChat's declarative UI description and interaction model. It enables the backend to describe supported user interfaces without shipping arbitrary executable code to Flutter.

## Responsibility split
- **Django:** defines what the user needs to do, supplies data and business constraints, and may express presentation preferences.
- **GENUI:** resolves the interaction requirement into a suitable component description.
- **Flutter:** maintains the component catalog and actual widget implementations, renders descriptions, and submits user interactions.

## Component catalog
The Flutter catalog includes reusable standard components such as text fields, date pickers, dropdowns, cards, lists, charts, and forms. Custom components are first-class catalog entries when a domain interaction needs richer behavior—for example, availability calendars, seat selectors, product configurators, maps, or specialized visualizations.

Each component has a stable logical type ID, implementation, supported properties, expected data shape, supported interactions, and compatibility requirements. Backend definitions reference logical type IDs, not Dart class names.

## Resolution modes
1. **Automatic:** GENUI selects a compatible default for the interaction requirement.
2. **Preferred:** the backend suggests a component or style; GENUI may use it if compatible.
3. **Explicit:** the backend requests a specific registered type. If unavailable or incompatible, the system uses a defined fallback or reports incompatibility.

The resolver reasons over component metadata, not Flutter implementation details.

## Declarative description
A description may include component type and version, stable ID, display properties, content/data, child composition, validation constraints, and interaction/event identifiers. Components may be composed from reusable components. Dynamic data is supplied by the backend.

## Interaction lifecycle
Flutter handles local presentation state and component interactions, then submits structured results through the Interaction Protocol. The backend validates input and updates authoritative application/workflow state. Local temporary UI state must be distinguishable from confirmed backend state.

## Safety and compatibility
Only registered, allowlisted component types and properties are accepted. Arbitrary scripts, Dart code, or executable expressions from the backend are prohibited. Unknown components and unsupported versions receive safe fallback behavior. Detailed schemas and data-binding formats are future design work.

## Current implementation boundary (17 December 2026)

A backend `ConversationContextManager` now supports limited doctor-availability and pharmacy-hours follow-up context, entity updates, task switching, reset detection, and expiration. Doctor availability also supports calendar-week and calendar-month searches. This implementation does not constitute the general Action/Workflow engine specified by this document. Facility discovery remains a separate planned capability. See [Conversation Coordination and NLU](../backends/django_chat/CONVERSATION_COORDINATION.md) for implemented behavior and gaps.

## First implemented domain workflow — appointment booking

The Flutter client now contains an allowlisted GENUI component catalog for `specialty_picker`, `doctor_picker`, `appointment_date_picker`, `time_slot_picker`, `booking_summary`, and `confirm_booking_button`. The renderer maps these stable logical IDs to native Flutter widgets. Component events pass through a typed action handler; unknown component types receive a safe fallback. No backend-provided executable code is accepted.

The appointment booking page uses Django specialty, doctor, and availability APIs. Django owns slot generation, availability validation, appointment creation, and cancellation. A successful booking is persisted locally in Drift and appears in Ongoing. This is an initial feature-specific GENUI implementation; it does not yet implement the general server-driven A2UI message processor, generic Action Registry, or reusable Workflow Engine described by the broader platform specifications.
