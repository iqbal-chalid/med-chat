# MedChat — UI Guidelines

## 1. Purpose

This document defines the visual design principles and UI development conventions for MedChat.

The goal is to maintain a consistent, clean, accessible, and user-friendly interface across the application.

These guidelines apply to:

- Application pages.
- Chat interface.
- Reusable Flutter widgets.
- A2UI components.
- Future healthcare workflows.

The guidelines will evolve as the application develops.

## 2. Design Principles

MedChat follows these general design principles:

### 2.1 Clean and Minimal

Keep the interface simple and focused.

- Avoid unnecessary visual elements.
- Use whitespace to separate content.
- Prefer clear layouts over decorative complexity.
- Keep important actions easy to identify.

### 2.2 Conversational

The chat interface is the primary interaction model.

- Make messages easy to read.
- Clearly distinguish user and assistant messages.
- Keep message input accessible.
- Avoid visual distractions during conversations.

### 2.3 Consistent

Use shared theme definitions and reusable components.

- Avoid introducing arbitrary colors.
- Reuse spacing and typography conventions.
- Maintain consistent component behavior.
- Prefer shared widgets for repeated UI patterns.

### 2.4 Responsive

The application should work across different screen sizes.

- Avoid unnecessary fixed dimensions.
- Use flexible layouts where appropriate.
- Consider mobile screens as the primary development target.
- Use Widgetbook viewports to inspect different device sizes.

## 3. Theme and Colors

MedChat uses Flutter Material 3 with a centralized application theme.

The current visual identity uses teal as the primary color.

### 3.1 Color Palette

| Purpose         | Color                |
| --------------- | -------------------- |
| Primary         | `#16A38A`            |
| Primary light   | Defined in AppColors |
| Primary dark    | Defined in AppColors |
| Main background | Defined in AppColors |
| Primary text    | Defined in AppColors |
| Secondary text  | Defined in AppColors |

The primary teal color is used for important actions and user message bubbles.

The remaining color definitions should be maintained in `AppColors` rather than duplicated across individual widgets.

### 3.2 Color Usage

- Use the primary color for primary actions and emphasis.
- Use neutral surface colors for content areas.
- Use appropriate contrast between text and background.
- Avoid using the primary color for every visual element.
- Use semantic colors for success, warning, and error states when needed.

### 3.3 Theme Configuration

The application uses a centralized `AppTheme`.

Widgets should generally obtain their styling from:

```dart
Theme.of(context)
```

Use shared theme definitions rather than creating independent styling rules for every page.

## 4. Typography

Typography should prioritize readability.

Use Flutter's Material typography system through `ThemeData`.

Common text roles include:

| Role     | Usage                                           |
| -------- | ----------------------------------------------- |
| Display  | Large visual headings, when necessary           |
| Headline | Page-level headings                             |
| Title    | App bars and section headings                   |
| Body     | Main content and chat messages                  |
| Label    | Buttons, timestamps, and supporting information |

Guidelines:

- Use clear hierarchy between headings and body content.
- Keep body text comfortable to read.
- Avoid excessive font-weight variations.
- Use secondary text styles for timestamps and supporting information.
- Allow longer content to wrap naturally.

Prefer:

```dart
Theme.of(context).textTheme.bodyMedium
```

over defining arbitrary text styles repeatedly.

## 5. Layout and Spacing

Use consistent spacing throughout the application.

General recommendations:

- Use consistent padding within related components.
- Separate major sections with sufficient whitespace.
- Avoid tightly packed interactive elements.
- Keep content aligned to a clear layout structure.
- Use flexible widgets such as `Expanded`, `Flexible`, and `ConstrainedBox` where appropriate.

Avoid hardcoding dimensions when a responsive layout can achieve the same result.

Fixed dimensions are acceptable when they serve a specific purpose, such as icon sizes or minimum touch targets.

## 6. Chat Interface

The chat interface is the primary screen of MedChat.

Its main components are:

- ChatAppBar
- MessageList
- MessageBubble
- MessageInput

### 6.1 Chat App Bar

The chat app bar provides application identity and conversation actions.

Current elements:

- Application title: MedChat.
- Subtitle: Your AI health assistant.
- New Chat action.
- Demo-only Reset Demo Data action.
- Logout action.
- Conversation history selection and Account conversation deletion are planned; they are not yet part of the current chat UI.

Guidelines:

- Keep the app bar visually simple.
- Use clear iconography.
- Make actions easy to identify.
- Avoid overcrowding the app bar.

### 6.2 Message List

The message list displays conversation messages in chronological order.

Guidelines:

- Display messages in a vertically scrollable list.
- Keep the newest messages accessible.
- Use consistent spacing between message bubbles.
- Support messages with different content lengths.
- Avoid unnecessary separators between messages.

### 6.3 Message Bubbles

User and assistant messages should be visually distinct.

**User messages**

- Align to the right.
- Use the primary teal color.
- Use contrasting text for readability.

**Assistant messages**

- Align to the left.
- Use a neutral surface background.
- Use the primary text color.

Both message types should:

- Have appropriate internal padding.
- Support multiline text.
- Wrap naturally.
- Display timestamps in a secondary text style.
- Maintain consistent corner radii.

### 6.4 Message Input

The message input area should remain accessible at the bottom of the chat screen.

Current elements:

- Text input field.
- Send action.

Guidelines:

- Use a clear placeholder.
- Support multiline input.
- Provide an easily accessible send button.
- Prevent empty or whitespace-only messages from being sent.
- Handle keyboard appearance without obscuring the input.
- Provide visual feedback for disabled or loading states when implemented.

### 6.5 Message Roles

The backend defines `USER`, `ASSISTANT`, and `SYSTEM` message roles. The normal chat UI displays `USER` messages as user bubbles and `ASSISTANT` messages as assistant bubbles. `SYSTEM` messages are internal context/instructions and are not displayed as ordinary chat bubbles. The role identifies the speaker; it does not generate an assistant response.

### 6.6 Authentication UI

The login page provides an explicit mode selector:
- Demo: local demo authentication through `DemoAuthRepository`.
- Account: remote email/password authentication through Django and JWT.

Both modes are currently supported. Account mode stores non-secret session metadata in SharedPreferences and JWT tokens in `flutter_secure_storage`. Registration and password-reset flows are not part of the current login UI. Avoid displaying development credentials or treating the prototype as a production authentication experience.

## 7. Reusable Components

Reusable components should be developed independently when they provide value across multiple screens or features.

Examples include:

- Buttons.
- Text fields.
- Cards.
- Dialogs.
- Bottom sheets.
- Loading indicators.
- Empty states.

Guidelines:

1. Give components a clear and focused responsibility.
2. Avoid embedding feature-specific business logic in generic UI components.
3. Expose configurable properties where appropriate.
4. Prefer composition over creating components with too many unrelated options.
5. Keep component styling consistent with the application theme.
6. Make components independently testable.

Not every widget needs to become a reusable component. Extract components when reuse, readability, or independent testing justifies it.

## 8. A2UI Components

MedChat uses A2UI to explore structured interactive UI within conversations.

A2UI components should follow the same visual language as native Flutter components.

Guidelines:

- Use the application theme where supported.
- Maintain consistent typography and spacing.
- Ensure interactive elements have clear affordances.
- Provide appropriate visual feedback.
- Keep component content readable.
- Avoid introducing a separate visual identity for A2UI-rendered content.

Custom components should be implemented as native Flutter widgets where appropriate.

For example, `DoctorCard` is a custom native component that can be used independently of the chat screen.

## 9. Iconography

Use icons that communicate their purpose clearly.

Guidelines:

- Prefer familiar icon representations.
- Maintain consistent icon sizing.
- Use appropriate visual weight.
- Avoid unnecessary decorative icons.
- Provide tooltips or accessible labels when an icon-only action is not self-explanatory.

Flutter Material icons may be used where appropriate.

## 10. Interaction and Feedback

Interactive elements should communicate their current state.

Consider the following states:

- Default.
- Pressed.
- Disabled.
- Loading.
- Success.
- Error.

Guidelines:

- Provide visual feedback after user interactions.
- Prevent duplicate submissions where necessary.
- Make destructive actions distinguishable.
- Use confirmation dialogs for actions that require user confirmation.
- Keep interaction behavior predictable.

## 11. Accessibility

Accessibility should be considered during component development.

Guidelines:

- Maintain sufficient text contrast.
- Support text scaling.
- Use semantic labels for important interactive elements.
- Avoid relying only on color to communicate meaning.
- Ensure interactive controls have appropriate touch targets.
- Support keyboard navigation where applicable.
- Avoid layouts that break when text becomes longer.

## 12. Widgetbook

Widgetbook is the preferred development environment for visually inspecting reusable components.

Current demonstrations include:

- A2UI Text.
- A2UI Button.
- A2UI Card.
- DoctorCard.

Guidelines:

- Add a use case when a component requires independent visual inspection.
- Demonstrate important component variations.
- Use representative sample data.
- Inspect components at different viewport sizes.
- Keep use cases focused on the component being demonstrated.

Widgetbook is a development tool and should not introduce runtime dependencies into the production application.

See [WIDGETBOOK.md](WIDGETBOOK.md) for setup and usage.

## 13. Testing UI Components

Important UI components should have widget tests where appropriate.

Tests should verify:

- Correct rendering.
- Important text and content.
- User interactions.
- Callback execution.
- Relevant visual states.
- Behavior with different content lengths.

Widgetbook is intended for visual inspection, while Flutter widget tests provide automated verification of component behavior.

## 14. UI Development Workflow

The recommended workflow is:

1. Define the component's responsibility.
2. Identify its visual and interaction requirements.
3. Implement the component using the application theme.
4. Create a Widgetbook use case when independent visual inspection is useful.
5. Inspect the component across relevant viewport sizes.
6. Add widget tests for important behavior.
7. Integrate the component into its feature.
8. Run Flutter analysis and relevant tests.

## 15. Current Interaction Notes

- The chat page displays a loading indicator while chat data is being initialized or reset.
- Chat errors are displayed in an inline error area.
- Reset Demo Data is shown only for demo users and requires confirmation.
- Logout requires confirmation.
- The reset behavior has been implemented, but the developer deferred investigation of an observed empty-chat result. Do not treat the reset UX as fully validated.

## 16. Future Design Considerations

As MedChat develops, the design system may expand to include:

- A more comprehensive semantic color system.
- Light and dark theme refinements.
- Standardized spacing and radius tokens.
- Shared form components.
- Healthcare-specific cards and selectors.
- Loading and streaming response indicators.
- Empty-state and error-state patterns.
- Accessibility improvements.
- Consistent A2UI component styling.

These are potential improvements, not all currently implemented features.

---

For the technical structure, see [ARCHITECTURE.md](ARCHITECTURE.md).

For the overall product direction, see [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md).
