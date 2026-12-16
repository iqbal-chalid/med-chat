# Conversation Coordination and Deterministic NLU

**Status:** Initial context-aware doctor/pharmacy routing implemented; NLU coverage is still being expanded.  
**Last updated:** 16 December 2026

## 1. Purpose

The chat request path now tries deterministic Natural Language Understanding (NLU) before invoking the configured AI provider. The goal is to handle recognizable, low-ambiguity requests in Django without paying the latency and token cost of a Gemma inference call. AI remains the fallback for messages that the current rules do not confidently handle or that need broader language understanding and conversation context.

This is an incremental implementation, not a claim that all user requests can already be understood by NLU.

## 2. Runtime flow

```text
Flutter Account chat
        |
        v
MessageListCreateView
  - save USER message
  - prepare recent conversation history
        |
        v
ConversationCoordinator.process(messages)
        |
        v
NLUEngine.process(latest user message)
        |
        +--> deterministic intent + entities
        |       |
        |       +--> GREETING: fixed bilingual greeting
        |       +--> DATE_TIME: Python/Django local date and time
        |       +--> FIND_AVAILABLE_DOCTORS: validate entities and
        |             query apps.healthcare availability service
        |
        +--> UNKNOWN / unsupported path
                |
                v
          configured responder factory
                |
                v
          GemmaResponder (or configured provider)

Coordinator response
        |
        v
Save ASSISTANT message -> Flutter displays response
```

The coordinator receives the prepared message history but NLU classifies the latest USER message. The full history is passed to the AI responder when the coordinator selects the fallback path.

## 3. Code organization

The current implementation is organized under `backends/django_chat/apps/chat/`:

```text
nlu/
├── __init__.py
├── models.py             # Intent enum and NLUResult dataclass
├── rules.py              # RuleBasedIntentDetector
├── entity_extractors.py  # Specialty, date, weekday, and facility extraction
└── engine.py             # NLUEngine orchestration

coordination/
├── __init__.py
└── coordinator.py        # ConversationCoordinator and response routing
```

`ConversationCoordinator` depends on injectable NLU, responder factory, healthcare availability service, and clock provider. This keeps the deterministic path testable and avoids constructing an AI provider unless the fallback is actually required.

## 4. Current deterministic intents

| Intent | Current behavior | AI inference |
|---|---|---:|
| `GREETING` | Return a fixed Indonesian or English MedChat greeting. | No |
| `DATE_TIME` | Return the current date/time from Django's configured local-time provider. | No |
| `FIND_AVAILABLE_DOCTORS` | Extract parameters, ask for missing specialty/date, reject past dates, or query the healthcare availability service. | No for the current coordinator path |
| `UNKNOWN` | Fall back to the configured responder. | Yes |

`GENERAL_CONVERSATION` and `OUT_OF_SCOPE_MEDICAL` are present in the intent model, but the current rule detector does not yet emit them as dedicated routes. Out-of-scope behavior is currently enforced through the configured AI system prompt for messages that reach the AI fallback.

### Greeting behavior

Greetings are deterministic. The current Indonesian response is:

> Halo! Saya MedChat, asisten kesehatan digital Anda. Saya siap membantu pertanyaan seputar layanan kesehatan. Ada yang bisa saya bantu hari ini?

The English greeting is also a fixed coordinator response. Neither greeting invokes Gemma.

### Doctor-availability behavior

For a recognized availability request, the entity extractor supplies available values such as specialty, date, and optional facility ID. The coordinator:

1. Requests a specialty when it is missing.
2. Requests a date when it is missing or not understood.
3. Rejects dates earlier than `timezone.localdate()`.
4. Calls `get_available_doctors(scheduled_date=..., specialty=..., facility_id=...)`.
5. Formats only the returned doctor/facility/interval data.

The healthcare service remains authoritative. The NLU layer must not invent doctors, facilities, or schedule intervals.

## 5. AI fallback and provider boundary

The coordinator receives a `responder_factory`; the factory is called only when no deterministic branch handles the message. The factory currently defaults to `get_responder()`. That preserves the existing `BaseResponder` provider boundary: Gemma is the current provider, while another configured provider can be substituted without changing NLU rules or the public chat API.

AI fallback is still required for open-ended conversation, multi-turn context questions, questions that are not covered by the deterministic rules, and any future intent that has not yet been implemented in the coordinator.

## 6. Benchmark source indicator

The development evaluation runner `apps/chat/tests/test_ai_responses.py` now calls `ConversationCoordinator`, rather than calling `get_responder()` directly. It wraps the responder factory so the source can be measured without guessing from response text:

- **NLU** means the coordinator returned without invoking the AI responder factory. It is printed in green.
- **AI** means the coordinator invoked the configured responder. It is printed in yellow.

The source label appears above each response and in the compact performance summary. `AI(s)` measures time inside the actual responder call. NLU responses should have zero or near-zero inference time. Missing token/timing values are displayed as `--`.

The source identifies the execution path, not semantic quality. An NLU-routed case may return a clarification question rather than a completed availability lookup. Likewise, a benchmark status of `OK` for a case without an explicit validator means the response was non-empty; it does not prove the response fully answered the user's intent.

## 7. Latest evaluation snapshot

The 11-case evaluation run on 3 December 2026 reported:

| Measure | Result |
|---|---:|
| Test cases | 11 |
| Cases with result status OK | 11 |
| Failed cases | 0 |
| NLU-routed cases | 5 (45.5%) |
| AI-routed cases | 6 (54.5%) |
| Total AI inference time | 345.94 seconds |
| Total case time | 345.96 seconds |

The recorded earlier evaluation baseline had 9 AI-invoked cases and 608.25 seconds of aggregate inference. The latest run used 6 AI-invoked cases (about 57.66 seconds of inference per AI case on average) and reduced aggregate inference by 262.31 seconds, approximately 43.1%. This is an observed end-to-end evaluation result, not a controlled claim that NLU alone accounts for every millisecond of the reduction; model inputs, outputs, and case routing also affect the total.

See [Local LLM Performance Baseline](performance/medchat_local_llm_performance_baseline.md) for the comparison and metric definitions.

## 8. Known coverage gaps

The latest source-labelled run shows useful remaining work:

- The test phrase asking for today's date was routed to AI. The current date/time patterns do not yet cover every natural-language variation.
- The phrase asking whether a general practitioner is available today was routed to AI. The current availability rule requires both a doctor term and a configured availability term; the wording using `ada` is not yet recognized.
- The request asking which specialties are available was routed through the doctor-availability NLU path, but there is not yet a dedicated `LIST_AVAILABLE_SPECIALTIES` intent/service response. A non-empty clarification response must not be treated as proof that a specialty catalogue was returned.
- The “next week” dermatologist request was routed to NLU, but relative date-range handling and a full week-range availability query are not yet established. Asking the user for a specific date is a valid clarification, not a completed search.
- Intent rules are pattern-based and can miss paraphrases, punctuation, or mixed-language phrasing.
- The current test set needs stronger semantic assertions for doctor/specialty/date results; non-empty response validation alone is insufficient.

## 9. Next development priorities

1. Add explicit rules and tests for the phrases that currently fall through to AI, starting with `ada dokter umum hari ini` and common current-date variants.
2. Add a dedicated list-available-specialties intent backed by the healthcare data/service layer.
3. Define date-range entities and service behavior for `minggu depan`, `weekend`, and explicit date ranges before routing them as successful searches.
4. Add NLU unit tests for positive matches, negative matches, ambiguity, missing entities, English/Indonesian, and mixed-language input.
5. Strengthen benchmark validators to check expected intent and meaningful domain output, not only non-empty response text.
6. Keep AI as a safe fallback when rules cannot confidently handle the request.

## Related documentation

- [Django Backend Guide](README.md)
- [Healthcare Domain Guide](backends/django_chat/HEALTHCARE.md)
- [Backend Architecture](ARCHITECTURE.md)
- [Project Overview](PROJECT_OVERVIEW.md)
- [Development Roadmap](DEVELOPMENT_ROADMAP.md)
- [Performance Baseline](performance/medchat_local_llm_performance_baseline.md)

## 10. Modular prompt assembly (4 December 2026)

The current `GemmaResponder` now uses `apps.chat.prompt_builder.PromptBuilder` to assemble the system instructions used for its final response-generation request. Prompt Builder is downstream of intent routing: deterministic NLU responses can still return without invoking the builder or Gemma. When AI generation is required, the responder builds the final message list and sends it to the configured provider.

```text
Latest user message + conversation history
                 |
                 v
       RuleBasedIntentDetector
          |             |
     recognized      not handled
          |             |
 deterministic       AI intent / existing
 response or         availability handling
 domain workflow          |
                          v
                    PromptBuilder
                          |
                          v
                    Gemma provider
                          |
                          v
                    Assistant response
```

The flow is conditional rather than a mandatory linear pipeline for every message. The builder is used for the final normal AI response and for the final response based on verified doctor-availability data. The separate AI intent-detection and availability-parameter extraction prompts remain dedicated requests and are not yet assembled through Prompt Builder.

### Prompt module layout and order

Prompt modules are stored under `backends/django_chat/config/prompts/` and loaded in this fixed order:

| Order | File | Responsibility |
|---:|---|---|
| 1 | `core.md` | MedChat identity and fundamental role |
| 2 | `scope.md` | Healthcare-administration scope and out-of-scope handling |
| 3 | `clarification.md` | Clarification behavior |
| 4 | `language_style.md` | Indonesian language and communication style |
| 5 | `identity.md` | Introduction and identity rules |
| 6 | `calendar.md` | Date and calendar interpretation |
| 7 | `safety.md` | Healthcare safety boundaries |
| 8 | `priorities.md` | Rule priority |
| 9 | `principles.md` | Main operating principles |

`PromptBuilder()` loads these files from the default Django project path, validates that the directory and every required non-empty module exist, and joins their contents into one core system instruction. `build_messages()` then preserves the established message order: assembled core prompt, optional dynamic date/time context, optional task context (for example, verified availability data), and conversation history.

The builder retains a legacy `core_prompt` constructor option for compatibility. The active `GemmaResponder` initialization now uses `PromptBuilder()` so the modular directory is the runtime source. The original `config/gemma_system_prompt.md` is retained as a reference/fallback and should not be deleted until the modular prompt has been reviewed and verified against it.

The module split improves maintainability and makes category-specific refinement possible. It does not, by itself, reduce the number of tokens: all nine modules are currently included in the assembled core prompt for every final AI response. Selective task-specific prompt composition is a later optimization, not part of this integration.

### Verification snapshot

On 4 December 2026, the modular integration was exercised through the AI response test suite. All 26 tests passed and `python manage.py check` reported no issues. This confirms the exercised application paths remain functional; it does not establish complete semantic equivalence with the original monolithic prompt or prove that every instruction is preserved. Those checks remain follow-up work.
## 8 December 2026 update — classifier labels, mobile test, and console output

The current supervised classifier uses `GREETING`, `DATE_TIME`, `FIND_AVAILABLE_DOCTORS`, `AI_REQUIRED`, and `OUT_OF_CONTEXT`. The runtime `Intent` enum was extended with `AI_REQUIRED` and `OUT_OF_CONTEXT` to resolve a label mismatch found during response testing. Keep the dataset, model classes, runtime enum, and coordinator routing synchronized.

The latest recorded training run used 293 training examples and 50 evaluation examples (10 per intent) and achieved 50/50 correct predictions. Treat the 100.00% result as specific to this held-out set; continue testing unseen, naturally phrased user messages and avoid evaluation leakage. The configured threshold remains 90%.

A physical mobile phone successfully exchanged messages with the Django development backend, and the user reported excellent responsiveness. This is qualitative confirmation only. Gemma/LiteRT-LM continues to run behind the backend on the development machine; the mobile app should call the Django API, not the local inference port directly.

The preferred console view now highlights the incoming question in light cyan/blue, NLU reply labels in green, AI/Gemma reply labels in yellow, and errors in red. Reply timing identifies the path as `[CHAT] [NLU] Reply in ... secs` or `[CHAT] [AI] Reply in ... secs`. The question line replaces the old request-received line; verbose history and intermediate coordinator timing lines were removed from the preferred view.


## 8 December 2026 — Flutter local-first online chat integration

The Flutter Account chat path now routes through `ChatCoordinator`, which implements the shared `ChatRepository` interface and composes `DriftChatRepository` with `RemoteChatRepository`. The coordinator persists each user message locally first, resolves/creates the remote Django conversation, posts the user message, fetches the remote message list after Django processing, marks the local user message synchronized, and persists the assistant response locally. `ChatCubit` continues to depend on the repository abstraction, and `ChatPage` obtains the shared `ApiClient` rather than creating a separate Dio instance.

Django remains responsible for NLU-first routing and invoking the configured AI responder when the message is not handled deterministically. Flutter does not invoke Gemma/LiteRT-LM directly. Basic authenticated login and a message-response exchange were confirmed from the Flutter app. Additional hard-question testing of the AI/Gemma fallback is pending, so this update does not claim that every AI-required path has been fully validated on the device.

The current synchronization implementation is a durable, chat-specific queue: `ChatSyncService` retries pending messages and deletion tombstones sequentially on chat initialization, connectivity restoration, app resume, and relevant operations. It is not a continuously scheduled background worker while the app is terminated, and full incremental history reconciliation remains incomplete. Per-message idempotency is implemented using a client-generated UUID v4 stored in Drift and enforced by Django. Generated ASSISTANT responses also persist a `reply_to` relationship to their originating USER message; the API exposes the UUID and Flutter persists it locally for stable response pairing. Flutter matches the remote USER message by `client_message_id`, and manual retry reuses the original UUID. Simultaneous first-time creation with the same key currently fails in the SQLite test environment with `database table is locked`; this concurrency case is deferred until PostgreSQL validation. See [Chat Message Idempotency](CHAT_MESSAGE_IDEMPOTENCY.md).


## Persistent message reply association (12 December 2026)

The coordinator-backed message creation path stores the originating USER message on each generated ASSISTANT record through `Message.reply_to`. This relationship is separate from the client idempotency UUID. The serializer returns the read-only UUID, and the Flutter client stores the resolved local relationship for display and restart persistence. See [Persistent Reply Association](CHAT_MESSAGE_REPLY_ASSOCIATION.md).

## Conversation context manager status (16 December 2026)

The initial backend implementation now supports doctor-availability and pharmacy-hours task continuation, partial entity updates, task switching, reset detection, task timestamps/expiration, and doctor-entity provenance. Manual testing confirmed doctor date follow-ups, pharmacy weekday follow-ups, doctor-to-pharmacy switching, and switching back to doctor availability. The developer reported 9 passing context-switching tests and 2 passing pharmacy-service tests. Broader task coverage and lifecycle behavior remain in progress. See [Conversation Context Manager Next Phase](CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md) for the design, boundaries, examples, and acceptance tests.


## Current doctor/pharmacy context behavior (16 December 2026)

The current implementation supports doctor availability and pharmacy opening-hours tasks with cross-turn context retention and task switching. For example, `Kalau Jumat?` retains the active doctor specialty and changes the date; `Kalau hari Minggu?` retains the pharmacy task and changes the requested day; a new doctor-availability request switches back from pharmacy to doctors. The initial context manager also supports reset detection, task timestamps/expiration, and doctor-entity provenance.

Pharmacy opening hours are read from `AppSetting` key `pharmacy_directory`, not from a normalized pharmacy model. The seed command provides fictional demo records only. See [Pharmacy Data Setup](backends/django_chat/PHARMACY_DATA_SETUP.md), [Healthcare Domain](backends/django_chat/HEALTHCARE.md), and the [canonical Conversation Coordination guide](backends/django_chat/CONVERSATION_COORDINATION.md).

Developer-reported focused verification on 16 December 2026: 9 tests passed in `apps.chat.tests.test_pharmacy_context_switching` and 2 passed in `apps.healthcare.test_pharmacy_services`.
