# Backend Application Architecture

## 1. Role of the backend

The backend is the authoritative application engine. In the target architecture it defines and executes business capabilities, workflows, state transitions, business rules, validation, authorization, and persistence. It also supplies application configuration, theme tokens, and declarative UI descriptions to the Flutter runtime.

The backend should not be reduced to a proxy for model calls. AI is one capability used by the application engine when natural-language interpretation is useful.

## 2. Current Django service

```text
backends/django_chat/
├── config/                  # Django project settings and URLs
├── apps/
│   ├── accounts/            # Account/AuthIdentity and JWT auth
│   └── chat/                # Conversation/Message, NLU, coordinator, and responders
├── requirements/
└── manage.py
```

### Accounts

- Django built-in User provides credential identity.
- Application `Account` and `AuthIdentity` map application ownership to authentication identity.
- JWT claims identify the application account.
- Chat queries are scoped to the authenticated account.

This separation avoids requiring the application domain and Flutter contract to depend directly on a custom Django User model.

### Chat

- Conversation and Message models use UUID primary keys.
- Message roles include USER, ASSISTANT, and SYSTEM.
- Client message creation is restricted to USER.
- Assistant/system records are backend-owned.
- Message creation invokes `ConversationCoordinator` and stores the resulting ASSISTANT response.
- `apps.chat.nlu` performs deterministic intent and entity recognition before any AI provider is constructed.
- `apps.chat.coordination` handles deterministic branches and invokes the responder factory only for fallback cases.

### Responders

`apps.chat.responders` defines:

- `BaseResponder`: common interface.
- `SimpleResponder`: fixed development/test response.
- `GemmaResponder`: calls local LiteRT-LM OpenAI-compatible endpoint.
- `AIProviderError`: normalized provider failure.
- `get_responder()`: selects the provider from Django settings.

The provider is selected through `AI_PROVIDER`. Gemma configuration is environment-driven. The rule-based `NLUEngine` currently recognizes greetings, selected date/time phrases, and a subset of doctor-availability requests. The coordinator handles these deterministically and sends unhandled messages to the AI responder. Date/time phrase coverage still has gaps. Calendar-week and calendar-month doctor-availability ranges are now supported, while arbitrary explicit ranges remain incomplete; questions that fall through to Gemma can still receive incorrect calendar answers.

### Healthcare

The current `apps.healthcare` app contains facility, department, doctor, assignment, MedicalSpecialty, schedule, and appointment models. Specialty is normalized and linked from DoctorAssignment. The seed command creates demonstration data for November–December 2026. Recognized availability requests are routed from NLU to the availability service; its verified doctor/schedule results are authoritative and must not be fabricated by the model. Complete booking APIs and concurrency-safe overlap prevention remain future work. See [Healthcare Domain](backends/django_chat/HEALTHCARE.md).

## 3. Target application engine

The following logical modules are proposed; they are not yet implemented as separate Django apps:

### Action registry

Describes available capabilities using stable identifiers, descriptions, input/output schemas, permissions, execution characteristics, and confirmation requirements. Registry entries should map to trusted backend handlers.

### Action executor

Resolves an allowed action and invokes its backend implementation. It owns application-level execution and error normalization. Model output must never be executed as arbitrary code or used to bypass permissions.

### Workflow engine

Owns workflow definitions, active instances, collected parameters, current state, transition history, and completion/cancellation. It supports independent actions as well as flexible multi-step flows. Flows may branch, revisit prior steps, pause/resume, or be redirected by the user.

### AI orchestration

Builds bounded context for the configured AI provider, receives a structured provider-neutral interpretation, and maps the proposal to known actions/workflow transitions. AI is optional for deterministic events such as a user selecting an already-presented option.

### UI/configuration service

Provides server-driven app identity, theme tokens, welcome content, and declarative GENUI component descriptions. Payloads must use supported component types and versioned schemas.

## 4. Proposed request/response lifecycle

1. Authenticate the user and resolve the app/business context.
2. Load current conversation and workflow state.
3. Receive either natural-language input or a structured component event.
4. For natural-language input, run deterministic NLU rules first.
5. Handle a recognized deterministic intent directly through coordinator/domain services; otherwise invoke the configured AI provider with relevant context and conversation history.
6. As the future action/workflow architecture is implemented, normalize any AI proposal through a provider-neutral contract and resolve it against the action registry and current workflow.
7. Apply business rules, authorization, and required confirmation policy.
8. Execute the action or request more user input.
9. Return message, data, UI description, and updated workflow state.

The backend owns steps 1, 2, 6, 7, 8, and 9. AI contributes interpretation in step 4/5. A component event may skip AI entirely.

## 5. AI response contract status

Not finalized. Candidate concepts include a short optional message, intent, extracted parameters, and a proposed next step (respond, clarify, or action/transition). The final contract should be based on the workflow model and action registry, not designed as a simple single-action chatbot response. The AI proposal is not itself authorization or execution.

## 6. Data ownership and boundaries

- Backend owns authoritative business data and workflow state.
- Flutter may maintain transient presentation state and locally persisted authenticated chat data through Drift.
- AI receives only the context needed for the current task.
- AI output is untrusted input and must be parsed/validated before use.
- Provider-specific request/response formats remain inside provider adapters.
- Client contracts should use stable IDs and provider-neutral data structures.

## 7. Operational considerations

- Do not hold database transactions open while waiting for slow model inference.
- Use idempotency for operations that may be retried.
- Separate message persistence from action execution where appropriate.
- Track workflow transitions and consequential operations for auditability.
- Use timeouts, normalized provider errors, and explicit retry behavior.
- Avoid model calls for deterministic workflow transitions.
- Keep configuration secrets in `.env`; never commit local `.env` files.
- Keep CORS permissive only in local development; production must use explicit origins and HTTPS.

## 8. Future portability

Django is the current backend, but the mobile client and AI contract should not rely on Django ORM models, Django auth internals, or LiteRT-LM-specific response structures. If the server implementation changes later, the public API and workflow/UI protocols should remain stable where possible.


## Related documentation

- [Project Overview](PROJECT_OVERVIEW.md)
- [Backend Services Overview](backends/README.md)
- [Backend Repository Architecture](backends/ARCHITECTURE.md)
- [Conversation Coordination and NLU](backends/django_chat/CONVERSATION_COORDINATION.md)
- [Platform Architecture](platform/ARCHITECTURE.md)
- [Development Roadmap](DEVELOPMENT_ROADMAP.md)

## 9. Prompt assembly in the current Gemma responder

The current Gemma response path separates intent handling from prompt assembly. Rule-based intent handling may produce a deterministic response without AI. When the responder needs a final model-generated answer, `PromptBuilder` assembles the system prompt from nine Markdown modules under `config/prompts/`, then adds dynamic date/time context, optional task context, and conversation history in that order.

Prompt Builder is a composition component, not an intent detector, workflow engine, or AI provider. The current integration does not require every request to pass through it: deterministic NLU responses bypass final AI generation. Dedicated AI intent-detection and availability-extraction calls still use their own prompts.

All nine modules are currently loaded for each final AI response. Category-specific module refinement is now possible, but selective loading and prompt-token optimization have not yet been implemented. The original monolithic prompt remains as a reference/fallback pending equivalence review. See [Prompt Builder integration](backends/django_chat/CONVERSATION_COORDINATION.md#10-modular-prompt-assembly-4-december-2026).
## 10. NLU-first request handling and local mobile testing (8 December 2026)

The chat request path uses deterministic rule-based intent detection first and the supervised scikit-learn classifier when the rules return `UNKNOWN`. Supported deterministic intents and healthcare service operations should be handled in Django without an LLM call. The responder is the fallback for requests that require generated content. The classifier's five labels are `GREETING`, `DATE_TIME`, `FIND_AVAILABLE_DOCTORS`, `AI_REQUIRED`, and `OUT_OF_CONTEXT`; the model labels, runtime enum, and coordinator routing must remain synchronized.

A physical mobile phone has successfully used the Django development API over the local network. The phone communicates with Django; the local LiteRT-LM/Gemma service remains behind the backend on the development machine. This separation keeps the large local model and its inference endpoint out of the mobile client. The reported responsiveness is qualitative and should be supplemented with route-specific timing measurements before drawing benchmark conclusions.


## 11. Flutter local-first chat and idempotent message submission (12 December 2026)

The current authenticated chat path uses the following client-side composition:

```text
ChatPage
  └── ChatCubit
        └── ChatCoordinator (ChatRepository)
              ├── DriftChatRepository (local persistence)
              └── RemoteChatRepository
                    └── RemoteChatDataSource
                          └── shared ApiClient / Dio
                                └── Django Chat API
```

`ChatCoordinator` keeps the UI-facing repository contract provider-neutral. It writes a user message to Drift before attempting the network request. `ChatCubit` generates a UUID v4 for each new USER message, and Drift persists it as `client_message_id`. The same UUID is sent on every retry of that logical message. After posting, the client fetches the remote transcript, reconciles the USER message by `client_message_id` rather than message content, updates local synchronization metadata, and inserts the ASSISTANT response into Drift. The response's `reply_to` UUID is resolved to the local USER message and persisted as `replyTo`; the message list uses this explicit relationship for pairing. Reads remain local through the coordinator.

The Django message-create endpoint validates the key and enforces uniqueness within the conversation. A completed duplicate returns the existing USER message (HTTP 200); an active duplicate returns HTTP 202; a key reused with a different payload returns HTTP 409. Failed messages can be retried with the same key. When the server reports that processing is still active, the Flutter repository polls the transcript instead of submitting a new UUID. The Flutter client does not call LiteRT-LM or Gemma directly.

Per-message idempotency and persistent USER-to-ASSISTANT reply association are implemented. A chat-specific `ChatSyncService` persists and processes pending messages and deletion tombstones sequentially; it is invoked during chat initialization, connectivity restoration, app resume, and relevant chat operations. It is not a continuously running background worker while the app is terminated, and complete incremental remote-history reconciliation remains future work. SQLite does not provide effective row-level `select_for_update()` locking, and the simultaneous first-submission test currently encounters `database table is locked` in the SQLite test environment. This concurrency case is deferred until PostgreSQL migration and validation.


## 12. Application configuration implementation (9 December 2026)

The current Django backend includes `apps.configuration`, which provides global settings and language-specific content through a public read-only endpoint. Flutter currently uses the localized `welcome_message` returned for the saved language preference. This is a limited implemented slice of the target UI/configuration service; server-driven theme/branding, versioning, caching, and general declarative UI configuration remain unimplemented.


## Persistent message reply association (12 December 2026)

The Django `Message` model now has a nullable self-referencing `reply_to` foreign key. The message creation flow sets it on each generated ASSISTANT response, and the serializer returns the related USER message UUID as a read-only field. Flutter maps that server UUID to the stable local USER message identity and persists it in Drift schema v7. This keeps response pairing deterministic across offline synchronization and application restarts; older messages without an explicit association continue through the legacy compatibility path. See [Persistent Reply Association](CHAT_MESSAGE_REPLY_ASSOCIATION.md).

## Conversation context manager implementation (17 December 2026)

`ConversationContextManager` is implemented between current-message NLU and domain orchestration. The initial slice supports doctor-availability and pharmacy-hours continuation, explicit entity updates, task switching, reset detection, task timestamps/expiration, and entity provenance. It is intentionally narrower than a general workflow engine; broader task schemas, explicit-clearing semantics, ambiguity handling, and suspend/resume policy remain future work. See [Conversation Context Manager](CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md).

Doctor availability now supports specific dates, calendar weeks, and calendar months. Month requests are expanded to full calendar boundaries and searched date by date. Facility discovery remains a separate planned capability: general facility listing must not inherit active doctor context, while specialty-filtered facility listing must return facilities only, without doctor schedules.


## Web administration architecture

The staff-facing web Admin is a separate React/Next.js client in `med_chat_admin/`. It uses the centralized `backends/django_chat/web_admin_api/` integration layer and communicates with Django through REST/JSON. The API bridge is frontend-independent; it is not a React-specific Django app and does not own business-domain logic.

The Flutter patient client in `med_chat/` remains separate and is not replaced by the web Admin. Both clients share the Django backend, but they have different user experiences and API needs.

See [Web Admin Architecture](WEB_ADMIN_ARCHITECTURE.md) for details.
