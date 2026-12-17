# MedChat Widgetbook

**Last updated:** 26 November 2026

This directory contains the separate Widgetbook application for **MedChat**. Widgetbook provides an isolated environment for developing, previewing, and inspecting reusable UI components.

## Requirements

- Flutter and Dart versions compatible with the Widgetbook `pubspec.yaml`.
- The main MedChat application in the parent directory.

## Getting Started

From this directory:

```bash
flutter pub get
flutter run
```

To run on Chrome:

```bash
flutter run -d chrome
```

## Available Use Cases

| Use case | Description |
|---|---|
| A2UI Text | Demonstrates text rendering through A2UI. |
| A2UI Button | Demonstrates button rendering and action events. |
| A2UI Card | Demonstrates card rendering through A2UI. |
| Doctor Card | Demonstrates the native MedChat DoctorCard widget. |

## Project Structure

```text
widgetbook/
├── lib/
│   ├── use_cases/
│   │   └── a2ui/
│   │       ├── text_use_case.dart
│   │       ├── button_use_case.dart
│   │       ├── card_use_case.dart
│   │       └── doctor_card_use_case.dart
│   └── main.dart
├── test/
└── pubspec.yaml
```

Use cases are registered manually in `lib/main.dart`.

## A2UI Integration

The demonstrations use:
- `MessageProcessor<ComponentImplementation>` to process A2UI messages.
- `basicCatalog()` to provide the standard component catalog.
- `A2uiSurface` to render the resulting UI.

A2UI component identifiers must use valid identifiers. Use camelCase names such as `buttonLabel` and `cardContent`; avoid hyphens.

## Adding a New Use Case

1. Create a Dart file under `lib/use_cases/`.
2. Implement the widget or A2UI demonstration.
3. Import and register the use case in `lib/main.dart`.
4. Run Widgetbook and inspect the result.
5. Add a test when the component has behavior that should be automatically verified.

For native MedChat widgets, import the component from the main application through the configured local package dependency.

## Code Quality

Analyze Widgetbook:

```bash
flutter analyze
```

Run Widgetbook tests:

```bash
flutter test
```

## Relationship to the Main Application

Widgetbook is a separate Flutter application that uses the main MedChat project as a local path dependency. The main application source remains in the parent `med_chat/` directory. Widgetbook is intended for component development and visual inspection, not as the production application. The main app uses authenticated chat with Drift-backed local persistence and a `ChatCoordinator` that connects to Django. Django routes messages through its NLU-first `ConversationCoordinator`, using deterministic handling for supported requests and the configured responder as an AI fallback. This does not change the Widgetbook app or its component use cases. Live-chat rendering of server-provided A2UI/GENUI descriptions, structured AI orchestration, and workflow integration remain future work.

For more information, see:
- [Project Overview](../../PROJECT_OVERVIEW.md)
- [Architecture](../../ARCHITECTURE.md)
- [UI Guidelines](../../UI_GUIDELINES.md)
- [Widgetbook Guide](../../WIDGETBOOK.md)


For the repository-wide entry point, see the [root README](../../../README.md) and the [documentation index](../../README.md).


## Backend conversation behavior boundary (17 December 2026)

Doctor/pharmacy follow-up context and calendar-week/month interpretation are resolved by Django. The Flutter client persists and renders the resulting messages; it does not own healthcare intent resolution or schedule lookup.


## Backend conversation behavior boundary (17 December 2026)

Doctor/pharmacy follow-up context and calendar-week/month interpretation are resolved by Django. The Flutter client persists and renders the resulting messages; it does not own healthcare intent resolution or schedule lookup.


## Backend conversation behavior boundary (17 December 2026)

Doctor/pharmacy follow-up context and calendar-week/month interpretation are resolved by Django. The Flutter client persists and renders the resulting messages; it does not own healthcare intent resolution or schedule lookup.
