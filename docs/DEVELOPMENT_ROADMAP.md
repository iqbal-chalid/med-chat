# Development Roadmap

This roadmap records the intended development sequence. Update the status as work is completed; planned items are not implemented functionality.

## Phase 1 — Foundation and UI development tooling

**Current phase — foundation and Widgetbook setup are in place; reusable component catalog is next.**

- [x] Initialize Flutter project.
- [x] Configure GoRouter.
- [x] Create ChatPage.
- [x] Create shared AppColors and AppTheme.
- [x] Add `shadcn_flutter`.
- [x] Add `shadcn_flutter_material`.
- [x] Create UI Playground for component exploration.
- [x] Verify navigation from ChatPage to `/playground`.
- [x] Create a separate Flutter project for Widgetbook under `widgetbook/`.
- [x] Add the main MedChat project as a local Widgetbook dependency.
- [x] Configure Widgetbook device viewport previews with `ViewportAddon`.
- [x] Configure Widgetbook Material theme preview using `AppTheme.light` and `MaterialThemeAddon`.
- [x] Run `flutter analyze` in Widgetbook successfully.
- [ ] Build the first reusable MedChat component catalog (buttons, text fields, cards, etc.).
- [ ] Add Widgetbook use cases for component variants, states, and responsive behavior.
- [ ] Integrate the shadcn theme configuration into Widgetbook use cases.
- [ ] Finalize the web URL strategy decision.
- [ ] Clean up temporary playground navigation when appropriate.
- [ ] Establish initial tests and project conventions.

## Phase 2 — AI integration

- [ ] Define the chat message and conversation data models.
- [ ] Define an AI service interface independent of a specific model.
- [ ] Evaluate Gemma 4 and suitable smaller on-device models for the target devices.
- [ ] Implement a basic local inference experiment.
- [ ] Handle loading, errors, cancellation, and conversation state.
- [ ] Keep model output separate from business operations.

## Phase 3 — GenUI

- [ ] Define a constrained, versioned UI-description format.
- [ ] Define the supported component catalog.
- [ ] Implement a renderer for supported components.
- [ ] Validate model-produced UI descriptions before rendering.
- [ ] Connect UI actions to application callbacks/use cases.
- [ ] Add tests for valid, invalid, and unsupported UI descriptions.

## Phase 4 — Healthcare workflows

Use simulated data initially.

- [ ] Define doctor and specialty domain models.
- [ ] Implement doctor discovery.
- [ ] Display doctor details.
- [ ] Define appointment and availability models.
- [ ] Implement appointment selection and booking simulation.
- [ ] Implement appointment viewing and management.
- [ ] Add a basic patient profile experience.
- [ ] Validate all workflow actions in application/domain logic rather than relying on AI output.

## Phase 5 — Refinement

- [ ] Improve responsive layouts and accessibility.
- [ ] Add empty, loading, and error states.
- [ ] Add unit and widget tests.
- [ ] Review privacy and security assumptions.
- [ ] Review healthcare safety messaging.
- [ ] Evaluate performance and model suitability.
- [ ] Prepare a demo flow and screenshots.

## Development notes

- Prefer incremental implementation and test each step before adding another layer.
- Use mock data until real persistence or backend integration is justified.
- Do not describe a planned feature as complete in the README.
- Keep this roadmap updated when scope or priorities change.
