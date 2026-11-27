# MedChat Widgetbook

## Purpose

This is the separate Widgetbook application for developing and inspecting reusable Flutter components. In the target server-driven architecture, the supported component catalog is the vocabulary that the backend may use when describing UI for Flutter to render.

## Run

```powershell
flutter pub get
flutter run
```

For Chrome:

```powershell
flutter run -d chrome
```

## Current use cases

- A2UI Text.
- A2UI Button.
- A2UI Card.
- Native Doctor Card.

Use cases are registered in `lib/main.dart`.

## Project relationship

Widgetbook is a separate Flutter application that uses the main MedChat project as a local path dependency. Keep reusable widget source in the main app and import it into Widgetbook. Do not duplicate production component implementations in the catalog app.

## Future catalog direction

Prioritize business-neutral components that can be reused across domains:

- Text, rich text, buttons, cards.
- Single/multiple selection lists.
- Input fields and grouped forms.
- Date/time and schedule selectors.
- Review/summary panels.
- Status, progress, loading, empty, and error components.

This is a proposed catalog, not a statement that every item already exists.

## Component requirements

- Stable component identifier and versioned property schema.
- Structured event names and typed values.
- Responsive layouts and accessibility semantics.
- Loading, empty, error, disabled, and selected states where relevant.
- Safe handling of missing or malformed properties.
- Widgetbook examples and tests for interactive behavior.

The server may compose supported components and provide their data/properties. It cannot create a new native Flutter widget simply by naming it in JSON. Adding a new generic rendering/native capability may require a Flutter update.

## A2UI notes

The current demonstrations use the A2UI integration and its processor/catalog/surface renderer. Keep identifiers valid for the package in use. The future production protocol should be explicitly versioned, allowlisted, and declarative; do not execute arbitrary code supplied by the server.

## Add a use case

1. Add a Dart file under `lib/use_cases/`.
2. Implement a focused component demonstration.
3. Register it in `lib/main.dart`.
4. Inspect different viewport sizes and component states.
5. Add tests for important interactions.
6. Update documentation when catalog conventions change.
