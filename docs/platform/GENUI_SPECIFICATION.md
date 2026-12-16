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

## Conversation context manager status (16 December 2026)

The initial backend implementation now supports doctor-availability and pharmacy-hours task continuation, partial entity updates, task switching, reset detection, task timestamps/expiration, and doctor-entity provenance. Manual testing confirmed doctor date follow-ups, pharmacy weekday follow-ups, doctor-to-pharmacy switching, and switching back to doctor availability. The developer reported 9 passing context-switching tests and 2 passing pharmacy-service tests. Broader task coverage and lifecycle behavior remain in progress. See [Conversation Context Manager Next Phase](../CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md) for the design, boundaries, examples, and acceptance tests.
