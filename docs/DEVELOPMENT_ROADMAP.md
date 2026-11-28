# MedChat — Development Roadmap

This roadmap distinguishes verified work from proposed architecture. It is intentionally incremental; the platform vision should guide decisions without forcing all future components into the current prototype at once.

## Completed foundation

### Project and client foundation

- Flutter app structure and routing.
- Authenticated bottom navigation with Chat, Ongoing, Actions, and Profile destinations.
- Ongoing Active/History placeholder, Actions placeholder, and Profile account/logout page.
- Demo and Account authentication modes.
- Cubit-based state management.
- Local Drift and remote Django chat repository abstraction.
- Dio networking and JWT token storage.
- A2UI/GENUI component exploration and Widgetbook catalog.

### Django authentication and chat

- Django/DRF service structure.
- Built-in Django User credentials mapped to application Account/AuthIdentity.
- JWT login and refresh endpoints.
- Account-scoped conversations and messages.
- USER/ASSISTANT/SYSTEM message roles and backend ownership restrictions.
- 17 chat tests passed in the latest recorded backend verification.

### Local AI integration

- LiteRT-LM 0.20.0 installed on Windows.
- Gemma 4 E2B imported and served locally.
- Django `BaseResponder` abstraction with Simple and Gemma providers.
- Environment-based provider/model/URL/timeout/system-prompt configuration.
- Django saves user and assistant messages around inference.
- Two real mobile exchanges completed successfully.

### Long-running inference UX

- Dio receive timeout increased to 120 seconds (connect 15s, send 30s).
- `ChatState.isSending` added.
- User message appears immediately.
- Typing indicator remains visible while AI is generating.
- Input/send control disabled during the request.
- Flutter remains responsive and scrollable during inference.
- `flutter analyze` passed after these changes.

### Performance baseline

- CPU/GPU/thread/speculative decoding experiments recorded in `docs/performance/medchat_local_llm_performance_baseline.md`.
- Default CPU produced the best measured decode result in the recorded tests.
- No permanent runtime tuning change was selected.

## Current stage: define the platform contracts

### 1. Define the Application Workflow Model

This should precede finalizing the AI Response Contract because AI needs to understand the current workflow state and the valid next transitions.

Questions to resolve:

- How are independent actions represented versus multi-step workflows?
- How are workflow instances and collected parameters stored?
- How can a workflow branch, revisit a previous step, pause, resume, or be cancelled?
- How do natural-language changes and structured widget events enter the same workflow?
- Which transitions can run automatically and which require user confirmation?
- How are workflow versions handled when definitions change?

### 2. Define the Action Registry

- Stable action identifiers and descriptions.
- Input/output schemas.
- Required context and authorization.
- Execution handler and result format.
- Whether an action is read-only, state-changing, or consequential.
- Whether confirmation is required.
- Relationship between actions and workflow transitions.

### 3. Define the AI Response Contract

After workflow/action concepts are clear, define a provider-neutral schema for:

- Optional short natural-language message.
- Intent and extracted parameters.
- Proposed transition/action or clarification request.
- References to known workflow context where necessary.
- Confidence/uncertainty handling if it proves useful.

The contract must express a proposal, not direct authorization to execute. Backend code owns action resolution and workflow progression. AI should not be required for deterministic widget events.

### 4. Define the Server-driven UI / GENUI Protocol

- Component catalog and component identifiers.
- Component property schemas.
- Data binding and interaction/event identifiers.
- Layout/composition rules.
- Error and unsupported-component fallback.
- Protocol/schema versioning and client capability negotiation.
- Accessibility and responsive behavior.

### 5. Define server-driven app configuration

- Business/app identity.
- Logo and asset references.
- Theme tokens and typography.
- Welcome/onboarding content.
- Feature/capability availability.
- Configuration versioning and caching.

## Later implementation phases

### Phase A — backend orchestration foundation

- Introduce workflow/action abstractions without coupling them to a specific model.
- Keep existing chat API functional during migration.
- Add deterministic workflow tests and action authorization tests.
- Establish application context boundaries.

### Phase B — GENUI runtime integration

- Implement a small generic Flutter renderer for a limited supported component set.
- Connect component events to backend workflow transitions.
- Use Widgetbook to test every generic component.
- Avoid business-specific Flutter screens where a generic component composition is sufficient.

### Phase C — server-driven branding/configuration

- Fetch app configuration and theme from backend.
- Apply supported theme tokens and branding assets.
- Define cache, refresh, and offline fallback behavior.

### Phase D — AI-assisted workflow coordination

- Connect provider-neutral AI contract to Django orchestration.
- Provide current workflow context and allowed capabilities to the model.
- Support intent interpretation, parameter extraction, clarification, and transition proposals.
- Ensure backend controls execution and user confirmation.
- Keep Gemma replaceable with another provider.

### Phase E — business-domain demonstrations

- Implement one complete business workflow (appointment booking is a possible example).
- Demonstrate both natural-language and GENUI input paths.
- Demonstrate user acceptance, rejection, modification, and redirection.
- Measure model calls, latency, workflow completion, and fallback behavior.

### Phase F — platform hardening

- Multi-tenant/business configuration if required.
- API and UI protocol versioning.
- Observability, retries, idempotency, and audit trail.
- Security/privacy review and production deployment.

## Current known technical follow-ups

- Define a shared client request ID/idempotency contract so a failed AI request can be correlated reliably with its persisted USER message and retried without duplicate messages or effects. The current Flutter reconciliation matches the latest persisted user message with identical content when local and server message IDs differ.
- Define the retry/resume behavior for AI-provider failures. The current UI displays a transient, conversation-specific error panel with expandable technical details; it does not persist the error as a chat message.
- Evaluate token refresh and expired-session recovery on Flutter.
- Test on Android Emulator/device in addition to Chrome.
- Continue benchmarking with representative MedChat tasks only when optimization is needed; keep generic baseline separate from end-to-end latency.

## Deferred topics

- Customer deployment topology and multi-tenancy details.
- Full healthcare domain model and production compliance.
- Provider selection beyond the initial local Gemma implementation.
- Broad native widget catalog beyond demonstrated business needs.


## Documentation

Use the [Documentation Index](README.md) to navigate the project guides and specifications. The [Flutter Client Guide](med_chat/README.md) records the current navigation and client behavior.


## Recently completed chat foundation

- Multi-session conversation history in the Chat experience, including selecting sessions, creating a new session, and deleting an individual session.
- Backend-assigned sequential session numbers for Account conversations, with deleted numbers not reused.
- Initial conversation title generation from the first user message.
- Per-conversation sending state and protection against stale asynchronous conversation selection results.
- Conversation-specific transient AI error presentation, including friendly default text and expandable technical details.
- Reconciliation of a USER message that was persisted by Django before AI-provider generation failed.
