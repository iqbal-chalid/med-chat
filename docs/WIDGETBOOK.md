# MedChat — Widgetbook Guide

## Purpose

Widgetbook is the isolated catalog for developing, previewing, and inspecting reusable Flutter components. In the long-term server-driven architecture, it is especially important because Flutter's supported component catalog defines what the backend can safely request through GENUI.

Widgetbook is a development tool, not the production application runtime.

## Getting started

From `med_chat/widgetbook/`:

```powershell
flutter pub get
flutter run
```

Run on Chrome:

```powershell
flutter run -d chrome
```

Analyze and test:

```powershell
flutter analyze
flutter test
```

## Current use cases

The current catalog includes demonstrations for:

- A2UI Text.
- A2UI Button.
- A2UI Card.
- Native Doctor Card.

Use cases are registered in `lib/main.dart`.

## Component catalog direction

The catalog should increasingly represent generic business-neutral components, for example:

- Text and rich text.
- Buttons and action groups.
- Cards and card collections.
- Single/multiple selection lists.
- Text, number, date, and other input controls.
- Forms and grouped fields.
- Date/time and schedule selection.
- Summary/review panels.
- Status, progress, loading, empty, and error views.

This list is a possible direction, not a claim that all components currently exist.

Prefer generic component capabilities. For example, a reusable `selection_list` is more valuable to the platform than a Flutter widget dedicated only to choosing a doctor. Business-specific labels, data, and rules should be supplied by the server.

## Component acceptance checklist

Before adding a component to the supported server-driven catalog, verify:

1. It solves a reusable interaction need across business domains.
2. Its identifier and property schema are stable and documented.
3. It has clear event semantics and returns structured values.
4. It supports loading, empty, error, disabled, and selected states where relevant.
5. It is responsive and accessible.
6. It handles malformed or missing properties safely.
7. It has a Widgetbook use case and tests for important behavior.
8. Its schema/version compatibility is documented.

## A2UI notes

The current demonstrations use the A2UI package integration, including a message processor, component catalog, and surface renderer. Keep component identifiers valid according to the A2UI implementation. The existing examples use camelCase identifiers for component properties.

The long-term GENUI protocol should be explicitly versioned and should not expose arbitrary executable code to the client. Whether the project continues with the current A2UI package or adopts a project-owned protocol should be decided before production implementation.

## Adding a use case

1. Create a Dart file under `lib/use_cases/`.
2. Build a focused example with representative data and states.
3. Import and register it in `lib/main.dart`.
4. Run Widgetbook and inspect different viewport sizes.
5. Add tests for meaningful interaction behavior.
6. Update this guide if the supported catalog or conventions change.

## Relationship to the main app

Widgetbook is a separate Flutter application and uses the main MedChat project as a local path dependency. The production app remains in `med_chat/`. Keep reusable component source in the main app and import it into Widgetbook rather than duplicating implementations.

## Conversation context manager status (16 December 2026)

The initial backend implementation now supports doctor-availability and pharmacy-hours task continuation, partial entity updates, task switching, reset detection, task timestamps/expiration, and doctor-entity provenance. Manual testing confirmed doctor date follow-ups, pharmacy weekday follow-ups, doctor-to-pharmacy switching, and switching back to doctor availability. The developer reported 9 passing context-switching tests and 2 passing pharmacy-service tests. Broader task coverage and lifecycle behavior remain in progress. See [Conversation Context Manager Next Phase](CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md) for the design, boundaries, examples, and acceptance tests.
