# Architecture

## 1. Architectural direction

MedChat follows a **feature-first structure with Clean Architecture principles**.

The intent is to keep business rules independent from Flutter UI and AI implementation details. The architecture is a direction for the project; introduce abstractions when they serve actual implementation needs rather than creating empty layers prematurely.

## 2. Intended application structure

```text
lib/
├── app/
│   ├── app.dart
│   ├── router.dart
│   └── di/
├── core/
│   ├── ai/
│   ├── genui/
│   ├── theme/
│   ├── widgets/
│   ├── utils/
│   └── errors/
└── features/
    ├── chat/
    │   ├── data/
    │   ├── domain/
    │   └── presentation/
    ├── doctors/
    │   ├── data/
    │   ├── domain/
    │   └── presentation/
    ├── appointments/
    │   ├── data/
    │   ├── domain/
    │   └── presentation/
    └── patient/
        ├── data/
        ├── domain/
        └── presentation/
```

This is the intended application structure; it does not imply that every folder or layer has already been implemented.

## 3. Development repository structure

The repository also contains a separate Widgetbook Flutter application:

```text
med_chat/
├── lib/                  # Main MedChat app
├── docs/                 # Project documentation
├── widgetbook/           # Development-time component preview app
│   ├── lib/
│   └── pubspec.yaml
└── pubspec.yaml
```

Widgetbook depends on the main MedChat package using a local path dependency. It imports the actual widgets and theme from MedChat; it should not become a second implementation of the same components.

## 4. Layer responsibilities

### Presentation

- Flutter pages, widgets, and state-management code.
- Displays domain data and collects user input.
- Invokes domain use cases or contracts.
- Must not contain authoritative business rules.

### Domain

- Business entities, value objects, repository contracts, and use cases.
- Defines rules for doctor discovery and appointment workflows.
- Should not depend on Flutter, GenUI widgets, or a specific AI model.

### Data

- Implements domain repository contracts.
- Owns data sources, DTOs, mapping, and persistence/network details.
- Can begin with in-memory or local mock data.

## 5. Core responsibilities

### `app/`

Application composition, router configuration, and dependency-injection setup.

### `core/ai/`

AI model integration and conversation orchestration. The AI layer should produce structured intent or response data; it should not independently execute healthcare business operations.

### `core/genui/`

The GenUI protocol and renderer. It translates approved, structured UI descriptions into application widgets. Keep rendering separate from model execution.

### `core/theme/`

Shared colors, typography, and theme configuration. The current `AppTheme.light` exposes Flutter Material `ThemeData` and uses the shared `AppColors` tokens. The shadcn_flutter theme configuration is a separate concern and must also be supplied where shadcn components are previewed.

### `core/widgets/`

Reusable widgets that are genuinely shared across features. These widgets should be implemented in the main MedChat package and previewed from the separate Widgetbook app.

### `core/utils/` and `core/errors/`

Shared utilities and common error types. Avoid turning `core/` into a home for unrelated feature code.

## 6. Development tooling boundary

Widgetbook is a developer tool, not part of the runtime app architecture. It previews actual MedChat components through a local package dependency. Its configured addons currently provide:

- Device viewport previews through `ViewportAddon`.
- Flutter Material theme previews through `MaterialThemeAddon` using `AppTheme.light`.

The current Material theme integration does not automatically configure `shadcn_flutter` components. See [Widgetbook Setup](WIDGETBOOK.md).

## 7. Dependency direction

The intended dependency direction is:

```text
Presentation ───────> Domain <─────── Data
                         ^
                         |
                 Application wiring
```

- Presentation depends on domain contracts.
- Data implements domain contracts.
- Domain does not depend on Flutter, data implementations, or AI libraries.
- Application composition connects implementations to contracts.

AI and GenUI are supporting mechanisms. They must not become the source of truth for business rules.

## 8. AI and business-logic boundary

The AI may interpret a request such as "I want to book an appointment with a cardiologist" and produce structured intent.

The application should then:

1. Validate the intent and required information.
2. Ask for missing information when necessary.
3. Query the doctor/availability domain workflow.
4. Present results through the UI.
5. Validate and execute a booking through the appointment domain workflow.
6. Return the authoritative result to the conversation.

Do not treat model-generated text as proof that an appointment exists or has been booked.

## 9. GenUI boundary

The GenUI renderer should receive a constrained, validated representation of UI—not arbitrary executable code from the model.

The renderer should:
- Support a known set of component types.
- Validate required properties and values.
- Handle unsupported component types safely.
- Route user actions back to application logic.
- Keep domain operations outside the renderer.

## 10. Navigation

GoRouter is used for application navigation.

Current routes:
- `/` — ChatPage.
- `/playground` — UI Playground.

The playground route is currently a development/testing route. Decide later whether it should remain available in production.

Flutter Web currently works with the default hash URL strategy, for example `/#/playground`. Clean path URLs require path URL strategy and appropriate hosting rewrites.

## 11. Current implementation versus target

The current implementation includes the app setup, routing, theme tokens, ChatPage, UI Playground, and a separate Widgetbook app configured with device viewport previews and the Material theme. The reusable component catalog, AI, GenUI, and healthcare workflows remain planned work.
