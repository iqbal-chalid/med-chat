# MedChat Widgetbook

This directory contains the Widgetbook application for **MedChat**.

Widgetbook provides an isolated environment for developing, previewing, and inspecting UI components without having to navigate through the main application.

It is used to experiment with Flutter widgets, A2UI components, and custom MedChat components.

## Requirements

- Flutter SDK 3.47.7 or compatible
- Dart SDK 3.13.5 or compatible
- The main MedChat application in the parent directory

## Getting Started

From this directory, install dependencies:

```bash
flutter pub get
```

Run Widgetbook:

```bash
flutter run
```

To run on Chrome:

```bash
flutter run -d chrome
```

## Available Use Cases

The current Widgetbook catalog includes:

| Use case    | Description                                        |
| ----------- | -------------------------------------------------- |
| A2UI Text   | Demonstrates text rendering through A2UI.          |
| A2UI Button | Demonstrates button rendering and action events.   |
| A2UI Card   | Demonstrates card rendering through A2UI.          |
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

The A2UI demonstrations use:

- `MessageProcessor<ComponentImplementation>` to process A2UI messages.
- `basicCatalog()` to provide the standard component catalog.
- `A2uiSurface` to render the resulting UI.

A2UI component identifiers must use valid identifiers. Use camelCase names such as `buttonLabel` and `cardContent`; avoid hyphens.

## Adding a New Use Case

1. Create a Dart file under `lib/use_cases/`.
2. Implement the widget or A2UI demonstration.
3. Register the use case in `lib/main.dart`.
4. Run Widgetbook and inspect the result.

For native MedChat widgets, import the component from the main application through the configured local package dependency.

## Code Quality

Analyze the Widgetbook project:

```bash
flutter analyze
```

Run tests:

```bash
flutter test
```

## Relationship to the Main Application

Widgetbook is a separate Flutter application, but it uses the main MedChat project as a local dependency.

The main application source code remains under the parent `med_chat/` directory. Widgetbook is intended for component development and visual inspection, not as the production application.

For more information, see the main project documentation:

- [Project Overview](../../docs/PROJECT_OVERVIEW.md)
- [Architecture](../../docs/ARCHITECTURE.md)
- [UI Guidelines](../../docs/UI_GUIDELINES.md)
