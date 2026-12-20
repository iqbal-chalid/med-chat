# MedChat — UI and GENUI Guidelines

## 1. Purpose

The long-term MedChat client is a generic Flutter runtime for a server-driven conversational application platform. Flutter should render business experiences from a constrained set of supported components and server-provided configuration rather than contain a separate page implementation for every business workflow.

These guidelines describe the intended direction. The current project contains component exploration and a Widgetbook app; the complete server-driven renderer is not yet implemented.

## 2. Design principles

- Conversation and interactive UI are complementary. A chat message can introduce a component, explain its purpose, or clarify a result.
- The application may present a form, schedule, selection list, card list, or other supported component as the primary interaction surface.
- Users must be able to inspect options and accept, reject, modify, or redirect them.
- Use concise conversational messages. Do not force every interaction into a long assistant response.
- The backend owns business-specific UI composition and data; Flutter owns rendering mechanics.
- Prefer generic component names such as `selection_list`, `date_picker`, and `summary_card`, not business-specific screen names such as `doctor_selection_page`.
- Components must have predictable behavior, accessibility semantics, and responsive layouts.

## 3. Server-driven theme and branding

The backend may provide configuration for:

- App name and logo/brand assets.
- Primary, secondary, background, surface, text, and status colors.
- Typography tokens and supported font choices.
- Border radius, spacing, and other bounded design tokens.
- Theme mode or appearance preferences when supported.

Flutter maps configuration tokens to its native theme system. The server should not send arbitrary Flutter code or unrestricted styling expressions. Unknown tokens should be ignored or handled through safe defaults.

Configuration should be versioned and have sensible cached/default behavior when the device is offline or the server cannot be reached. Asset URLs should be validated and loaded using a controlled asset policy.

## 4. GENUI component protocol

The server describes a component using a stable component type and structured properties. A conceptual example:

```json
{
  "component": "selection_list",
  "version": 1,
  "properties": {
    "title": "Choose a doctor",
    "selection_mode": "single",
    "items": [
      {"id": "doctor_001", "label": "Dr. A"},
      {"id": "doctor_002", "label": "Dr. B"}
    ]
  },
  "events": {
    "on_select": "workflow.input.doctor"
  }
}
```

This is an illustrative protocol sketch, not an implemented MedChat API schema.

Flutter resolves `component` against its registered catalog. The event identifier is sent back as structured user input. The backend interprets it in the context of the active workflow and applies business rules.

### Component design requirements

- Stable, documented component identifiers.
- Versioned property schemas.
- Strongly typed/validated input values.
- Stable item IDs; do not rely on display labels as identifiers.
- Explicit selection modes and interaction semantics.
- Loading, empty, error, disabled, and selected states where applicable.
- Accessibility labels and keyboard/screen-reader support.
- Responsive behavior on small and large screens.
- Safe fallback for unsupported component types or schema versions.

## 5. Client capability boundary

The server can compose and configure components that Flutter already supports. It cannot create a new native Flutter widget purely by sending a new JSON name.

A Flutter update is appropriate when:

- A new reusable generic component is required.
- A new renderer capability is needed.
- A new native/device API integration is required.
- A protocol version introduces a capability the installed client does not support.

A Flutter update should generally not be necessary merely to add a new business workflow using existing components.

## 6. Interaction patterns

### Conversational transition

Use a short assistant/application message to introduce the next task or explain why input is needed.

### Selection

Present a structured list/cards for bounded choices. Users may select an item or explain a different preference in natural language.

### Form/input

Use forms for multiple related inputs or structured information. Avoid asking the user to type data already available in the workflow context.

### Schedule/date/time

Use dedicated schedule/date/time components when the business domain requires them. The backend supplies available choices; Flutter presents them.

### Review and confirmation

For consequential operations, show a clear summary and explicit confirmation control when required by business rules. Distinguish viewing options from committing an operation.

### Change or cancellation

Users should be able to revise an earlier choice, request alternatives, or cancel. The backend workflow model must support this flexibility.

## 7. User control and status

The UI should make it clear whether the application is:

- Gathering information.
- Searching/preparing options.
- Presenting options for review.
- Waiting for user selection.
- Waiting for explicit confirmation.
- Executing an operation.
- Completed, cancelled, or failed.

Do not imply that an operation has completed merely because AI proposed it or the application displayed an option.

## 8. Current Flutter UI implementation

- Material 3 theme and centralized app colors/theme files.
- Authenticated app shell with Chat, Ongoing, Actions, and Profile bottom-navigation destinations.
- Chat page, message bubbles, message list, and message input.
- Ongoing displays locally persisted appointment records in Active and History; Actions remains a placeholder; Profile shows account information and logout.
- Sending state with typing indicator and disabled input while awaiting response.
- A2UI package smoke-test coverage and a feature-scoped GENUI catalog/renderer for doctor appointment booking.
- UI Playground and separate Widgetbook app.

The current live chat does not yet render arbitrary server-provided workflow UI definitions.

## 9. Avoid

- Business-specific widget identifiers where a generic component is sufficient.
- Arbitrary executable code in server UI payloads.
- Letting the model invent unsupported component types.
- Hard-coding business rules in Flutter.
- Treating every user interaction as a new AI chat request.
- Hiding important confirmation or failure states inside conversational text only.


## Related documentation

- [Documentation Index](README.md)
- [Project Overview](PROJECT_OVERVIEW.md)
- [Flutter Client Guide](med_chat/README.md)
- [Widgetbook Guide](WIDGETBOOK.md)
- [GENUI Specification](platform/GENUI_SPECIFICATION.md)
- [Platform Specifications](platform/README.md)


## Chat message errors

A failure to generate an AI response should be presented in the context of the user message and conversation that caused it, rather than as an unrelated global banner. Keep the default message concise and user-friendly. Technical details may be available through an explicit expand/collapse affordance for debugging.

Use a visually distinct error treatment with sufficient spacing from the associated message bubble. A transient generation error is presentation state, not a chat message, and must not be added to persisted conversation history. When the user switches conversations, the error must remain associated with its original conversation and message.


## Backend-owned conversation context (17 December 2026)

Follow-up interpretation, task switching, date-range resolution, and healthcare lookups remain backend responsibilities. Flutter should render the response and supported interaction state; it should not infer or merge doctor specialty/date context locally. Facility-discovery responses are expected to be plain facility lists, not schedule cards, unless a later server-driven UI contract explicitly specifies otherwise.


## Backend-owned conversation context (17 December 2026)

Follow-up interpretation, task switching, date-range resolution, and healthcare lookups remain backend responsibilities. Flutter should render the response and supported interaction state; it should not infer or merge doctor specialty/date context locally. Facility-discovery responses are expected to be plain facility lists, not schedule cards, unless a later server-driven UI contract explicitly specifies otherwise.


## Backend-owned conversation context (17 December 2026)

Follow-up interpretation, task switching, date-range resolution, and healthcare lookups remain backend responsibilities. Flutter should render the response and supported interaction state; it should not infer or merge doctor specialty/date context locally. Facility-discovery responses are expected to be plain facility lists, not schedule cards, unless a later server-driven UI contract explicitly specifies otherwise.

## Appointment chat interaction — 17 December 2026

The current appointment chat integration uses concise conversational transitions and compact, task-specific controls:

- Booking prompt: show one Booking action that opens the same appointment dialog as the toolbar calendar icon. Do not place a second Status action beside it or embed the full calendar in the chat bubble.
- Booking result: append an appointment information card to the conversation.
- Cancellation: show active appointment choices with per-appointment Cancel actions only when cancellation is requested. Confirm before executing cancellation.
- Cancellation result: append a separate cancellation event card. Preserve the original booking card and the chronological conversation history; do not mutate earlier event cards.
- Appointment status/history remains available through Ongoing or a separate status request.

These patterns are currently implemented for the appointment feature only; they do not imply a generic workflow renderer.

## Known text-rendering regression — 17 December 2026

Flutter Web/Chrome currently displays the chat but some schedule characters appear as missing-glyph squares and numeric text has unexpected spacing. The raw Django Markdown is correct in the reproduced case. Investigate client typography and Markdown rendering (font fallback, letter spacing, Unicode punctuation, list markers, and custom card/timestamp styles). Do not assume a backend data/Markdown defect without evidence. Confirm the fix on Chrome and Android.


## Chat-first navigation and shell (20 December 2026)

MedChat must remain a chat-first healthcare application. Do not introduce a conventional home dashboard or overview page as the post-login landing destination. After authentication, the primary experience is the Chat page. The primary bottom-navigation order is **Chat → Services → Status → Notifications**.

- **Chat** is the central conversational interface. Keep New Chat, History, and Copy Conversation actions on the same horizontal row as the Chat title. Do not add a booking shortcut to the Chat header; booking is available through conversational intent and Services.
- **Services** is the service discovery surface, with search and category filters where supported by the available service data.
- **Status** contains Active and History views for ongoing/completed/expired activity. Its badge represents active appointments only.
- **Notifications** is the notification inbox. Do not display a fabricated unread count; an unread badge requires a real notification data source.
- The global authenticated header has exactly two rows. Row one contains the account avatar/name on the left and a direct Settings action on the right. Tapping the avatar opens an account menu with Profile and Logout. Row two contains the active section title; on Chat, its action buttons share this row.

## Splash and transition behavior

Use two branded but non-interactive screens for distinct lifecycle moments:

1. Initial app-launch splash while local authentication/session restoration is in progress. A valid restored session proceeds directly to Chat; an unauthenticated session proceeds to Login.
2. A brief post-login transition after successful interactive authentication, then automatically navigate to Chat. This is a transition, not a welcome dashboard and not a user-selectable destination.

Do not show the post-login transition on every app resume or when restoring an already-authenticated session.

## Developer Settings layout

Developer Settings are debug-build-only. On mobile, use generous vertical spacing and clearly separated sections for environment/build information, backend URL configuration, URL presets, save/test actions, and connection feedback. Preset controls and primary actions must have comfortable touch targets. Keep technical Dart-define instructions secondary to the actual configuration controls. Never expose a runtime switch that lets a release build enable development mode.
