# UI Guidelines

## 1. UI direction

MedChat is a chat-first healthcare assistant. The visual experience should feel calm, clear, trustworthy, and approachable without looking like a clinical diagnostic tool.

The UI should prioritize:
- Readability and clear hierarchy.
- Calm, restrained use of color.
- Consistent spacing and component behavior.
- Accessible touch targets and contrast.
- Responsive layouts for mobile and web.

## 2. Component library

The project currently includes:

- `shadcn_flutter`
- `shadcn_flutter_material`

Use shadcn_flutter components where they provide useful consistency—for example buttons, cards, inputs, dialogs, and other interactive controls.

Flutter Material widgets may still be used where appropriate. Avoid mixing component systems arbitrarily within the same interaction; keep styling and behavior consistent.

The UI Playground is a development page inside the main MedChat app for exploring components. Widgetbook is a separate development app for cataloging and previewing reusable MedChat widgets in isolation. Neither is a user-facing product feature.

## 3. Theme and color tokens

The project has an app-level `AppColors` and `AppTheme`. Keep shared color decisions centralized rather than scattering raw color values across feature widgets.

The initial proposed palette is:

| Token | Suggested value | Purpose |
|---|---|---|
| Primary | `#16A38A` | Main actions and brand accent |
| Primary light | `#E5F5F1` | Soft primary backgrounds |
| Primary dark | `#117C69` | Stronger primary emphasis |
| Background | `#F8FAFC` | App background |
| Surface | `#FFFFFF` | Cards and panels |
| Surface secondary | `#F1F5F9` | Secondary surfaces |
| Text primary | `#1E293B` | Main text |
| Text secondary | `#64748B` | Supporting text |
| Text disabled | `#94A3B8` | Disabled text |
| Border | `#E2E8F0` | Dividers and outlines |
| Success | `#16A34A` | Successful states |
| Warning | `#F59E0B` | Caution states |
| Error | `#DC2626` | Errors and destructive actions |
| Info | `#2563EB` | Informational states |

Treat this as the proposed design palette. The actual source of truth is the current `AppColors` implementation; update this table if the code changes.

`AppTheme.light` currently returns Flutter Material `ThemeData` using `AppColors`. Widgetbook uses this theme through `MaterialThemeAddon`. The shadcn_flutter theme is configured separately (for example, through `ShadcnLayer`) and is not automatically applied by the Material theme addon.

## 4. Chat experience

- Distinguish user messages from assistant messages clearly.
- Keep message text easy to scan.
- Show loading or processing state when the assistant is working.
- Keep interactive GenUI content visually connected to the relevant conversation turn.
- Make actions explicit; do not imply an action succeeded until the application confirms it.
- Provide clear error and retry behavior.

## 5. GenUI components

GenUI should use a controlled component catalog rather than arbitrary model-generated widgets or executable code.

Potential component types include:
- Doctor cards.
- Availability selectors.
- Appointment summaries.
- Confirmation panels.
- Action buttons.

Each component should define its required data, validation rules, and allowed actions.

## 6. Healthcare content presentation

- Use plain, understandable language.
- Distinguish general health information from professional medical advice.
- Avoid alarming visual treatments unless communicating a genuine urgent warning.
- Do not imply that a doctor, appointment, or booking is real when using mock data.
- Make mock/demo status clear where users could otherwise misunderstand.

## 7. Accessibility and responsive behavior

- Maintain readable text sizes and sufficient color contrast.
- Do not use color as the only indicator of status.
- Provide labels for icon-only controls.
- Support keyboard navigation where applicable on web.
- Ensure layouts adapt to narrow mobile screens and wider browser windows.
- Use Widgetbook viewport presets to inspect component behavior at representative mobile screen sizes.

## 8. UI Playground and Widgetbook

- `/playground` is the UI Playground route in the main MedChat application. Use it for exploratory UI work.
- `widgetbook/` is a separate Flutter application. Use it to document and preview reusable components, their variants, and their states.
- Build reusable components in the main MedChat `lib/` package, then import those components into Widgetbook use cases. Avoid creating duplicate component implementations in the Widgetbook project.
- Widgetbook currently previews configured iOS and Android viewport sizes and uses `AppTheme.light` for Material widgets.
- Add the shadcn_flutter theme configuration to Widgetbook when shadcn-based component use cases are introduced.
