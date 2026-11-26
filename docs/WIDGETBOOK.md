# MedChat — Widgetbook

**Last updated:** 26 November 2026

## 1. Overview

MedChat uses Widgetbook as a separate Flutter application for developing, previewing, and visually inspecting reusable UI components.

Widgetbook provides an isolated environment where components can be tested independently of the main application screens.

It is particularly useful for:

- Developing reusable Flutter widgets.
- Inspecting component appearance.
- Exploring different component configurations.
- Testing responsive layouts.
- Demonstrating A2UI components.
- Reviewing UI consistency.

Widgetbook is a development tool and is not part of the production application runtime.

The main application now supports both local Demo chat and remote Account chat. This does not change Widgetbook registration or use cases; Widgetbook remains an isolated component-preview application. AI-generated chat responses and live-chat A2UI rendering are not implemented.

## 2. Project Structure

Widgetbook is located inside the main MedChat Flutter project.

```text
med_chat/
├── lib/
├── test/
├── widgetbook/
│   ├── lib/
│   │   ├── main.dart
│   │   └── use_cases/
│   │       └── a2ui/
│   │           ├── text_use_case.dart
│   │           ├── button_use_case.dart
│   │           ├── card_use_case.dart
│   │           └── doctor_card_use_case.dart
│   ├── pubspec.yaml
│   └── ...
└── pubspec.yaml
```

The Widgetbook application has its own `pubspec.yaml` and dependency configuration.

## 3. Dependency Configuration

Widgetbook uses the main MedChat project as a local path dependency.

In `widgetbook/pubspec.yaml`:

```yaml
dependencies:
  flutter:
    sdk: flutter

  med_chat:
    path: ../
```

This allows Widgetbook to import and preview components implemented in the main application.

Dependencies required by Widgetbook must also be declared in its own `pubspec.yaml`.

For example, A2UI packages used by the Widgetbook demonstrations must be available to the Widgetbook application independently.

## 4. Running Widgetbook

From the Widgetbook directory:

```bash
flutter pub get
flutter run
```

For example:

```powershell
cd widgetbook
flutter pub get
flutter run
```

Widgetbook can run on a supported emulator, physical device, or browser.

## 5. Manual Registration

MedChat uses manual Widgetbook registration in:

```text
widgetbook/lib/main.dart
```

The application registers folders, components, and use cases directly using Widgetbook's API.

This approach avoids generated directory registration and annotation-based code generation.

Conceptually, the registration hierarchy is:

```text
Widgetbook
   |
   └── Folder: A2UI
         |
         ├── Component: Text
         │     └── Use case: Text demonstration
         |
         ├── Component: Button
         │     └── Use case: Button demonstration
         |
         ├── Component: Card
         │     └── Use case: Card demonstration
         |
         └── Component: DoctorCard
               └── Use case: DoctorCard demonstration
```

When adding a new demonstration:

1. Create a use-case file.
2. Implement the component demonstration.
3. Import the use-case file in `main.dart`.
4. Register its folder, component, and use case.
5. Run Widgetbook and inspect the result.

## 6. Current Addons

Widgetbook is configured with the following addons:

### 6.1 ViewportAddon

Provides device viewport presets for inspecting components at different screen sizes.

Current configuration includes iOS and Android device presets.

This helps identify layout problems and responsive behavior.

### 6.2 MaterialThemeAddon

Provides MedChat's Material theme for component previews.

The current configuration uses `AppTheme.light` from the main application.

This allows components to be inspected using the application's Material `ThemeData`.

The current theme addon does not provide a dedicated `shadcn_flutter` theme integration.

## 7. Current Use Cases

The current Widgetbook demonstrations focus on A2UI and a custom native Flutter component.

### 7.1 Text

File:

```text
lib/use_cases/a2ui/text_use_case.dart
```

Demonstrates text rendering through A2UI using the standard component catalog.

### 7.2 Button

File:

```text
lib/use_cases/a2ui/button_use_case.dart
```

Demonstrates button rendering and interaction through A2UI.

The example includes an action event to explore how component interactions are represented.

### 7.3 Card

File:

```text
lib/use_cases/a2ui/card_use_case.dart
```

Demonstrates card rendering through A2UI.

### 7.4 DoctorCard

File:

```text
lib/use_cases/a2ui/doctor_card_use_case.dart
```

Demonstrates MedChat's custom native Flutter `DoctorCard`.

Unlike the standard A2UI component demonstrations, this use case previews a native Flutter widget directly.

The DoctorCard includes doctor information such as:

- Name.
- Specialty.
- Clinic.
- Years of experience.
- Optional rating and review count.
- Selection action.

The demonstration uses constrained width and scrolling to provide a more realistic preview.

## 8. A2UI in Widgetbook

The A2UI demonstrations use the A2UI Flutter integration.

The examples explore the following building blocks:

- `MessageProcessor<ComponentImplementation>`
- `basicCatalog()`
- `A2uiSurface`

These demonstrations help validate the A2UI integration independently of the main chat interface.

The Widgetbook examples are development demonstrations. They do not yet represent a complete AI-driven A2UI workflow.

## 9. Component Development Guidelines

When developing reusable components for MedChat:

1. Keep the component focused on a clear responsibility.
2. Prefer reusable widgets over duplicated UI implementations.
3. Use the MedChat application theme.
4. Avoid embedding business logic in presentation-only components.
5. Support different content lengths where appropriate.
6. Consider responsive behavior.
7. Add a Widgetbook use case when independent visual inspection is useful.

Not every widget requires a Widgetbook use case. Prioritize reusable components and components with important visual variations.

## 10. Testing Strategy

Widgetbook and Flutter automated tests have different responsibilities.

### Widgetbook

Use Widgetbook for:

- Visual inspection.
- Exploring component configurations.
- Reviewing layout behavior.
- Comparing viewport sizes.
- Demonstrating reusable components.

### Flutter tests

Use automated tests for:

- Widget rendering.
- User interactions.
- Callback execution.
- State changes.
- Important component behavior.

The main MedChat application contains the automated tests. Widgetbook is primarily used as a visual development environment.

## 11. Troubleshooting

### Missing package imports

If imports are unresolved in Widgetbook, verify that the required dependency exists in `widgetbook/pubspec.yaml`.

Then run:

```bash
flutter pub get
```

### Main application changes are not reflected

Verify that Widgetbook uses the correct local path dependency:

```yaml
med_chat:
  path: ../
```

Restart Widgetbook after significant changes.

### Layout looks incorrect

Use the viewport addon to inspect the component at different device sizes.

For components with long content, consider:

- `SingleChildScrollView`.
- `ConstrainedBox`.
- Flexible layouts.
- Appropriate maximum widths.

### A2UI component identifiers

A2UI component identifiers must follow valid identifier naming rules.

Use camelCase identifiers such as:

```text
buttonLabel
cardContent
doctorName
```

Avoid hyphens in identifiers.

## 12. Future Improvements

Potential future improvements include:

- More reusable MedChat components.
- Additional healthcare-specific component demonstrations.
- More component configuration examples.
- Dark theme previews.
- Additional responsive viewport configurations.
- More comprehensive visual regression testing.
- Further A2UI custom component integration.

These improvements will be introduced as the component library and application requirements grow.

---

For application design conventions, see [UI_GUIDELINES.md](UI_GUIDELINES.md).

For technical architecture, see [ARCHITECTURE.md](ARCHITECTURE.md).


## 13. Current Project Verification

Widgetbook remains a separate visual development application. On 26 November 2026, the main application reported a clean `flutter analyze` run and 5 passing focused ChatCubit tests. These checks should not be interpreted as a separate Widgetbook test result.
