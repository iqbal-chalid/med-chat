# Conversation Coordination and Deterministic NLU

**Status:** Implemented first version; rule and entity coverage is still being expanded.  
**Last updated:** 17 December 2026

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
| `FIND_AVAILABLE_DOCTORS` | Extract parameters, ask for missing specialty/date, reject past dates, or query the healthcare availability service for a date, calendar week, or calendar month. | No |
| `FIND_NEXT_AVAILABLE_DOCTOR` | Preserve the active specialty and search after the previously checked date for the earliest available schedule. | No |
| `UNKNOWN` | Fall back to the configured responder. | Yes |

`GENERAL_CONVERSATION` and `OUT_OF_SCOPE_MEDICAL` are present in the intent model, but the current rule detector does not yet emit them as dedicated routes. Out-of-scope behavior is currently enforced through the configured AI system prompt for messages that reach the AI fallback.

### Greeting behavior

Greetings are deterministic. The current Indonesian response is:

> Halo! Saya MedChat, asisten kesehatan digital Anda. Saya siap membantu pertanyaan seputar layanan kesehatan. Ada yang bisa saya bantu hari ini?

The English greeting is also a fixed coordinator response. Neither greeting invokes Gemma.

### Doctor-availability behavior

For a recognized availability request, the entity extractor supplies specialty, a specific date or calendar-week/calendar-month range, optional time period, and optional facility ID. The coordinator:

1. Requests a specialty when it is missing.
2. Requests a date or week when neither is supplied.
3. Rejects dates earlier than `timezone.localdate()` and clips the current-week range to today.
4. Calls `get_available_doctors(scheduled_date=..., specialty=..., facility_id=...)` for each date in a requested week or month. `minggu ini` / `minggu depan` map to Monday–Sunday; `bulan ini` / `bulan depan` map to full calendar months, including year rollover. A current-month query starts at today rather than searching past dates.
5. When the date is not yet known, discovers clinics that offer the specialty and requests an explicit numbered choice if multiple clinics match; a single matching clinic is selected automatically. If a date is already supplied, clinic selection is based on that date's actual availability.
6. For a week or month range, shows the nearest available day and its appointment intervals, then lists other days with availability. An explicit new month range takes precedence over a previously stored week range.
7. Formats only returned appointment intervals. Department and general working hours are intentionally omitted from patient-facing schedule results.

The healthcare service remains authoritative. The NLU layer must not invent doctors, facilities, or schedule intervals. A clinic choice is stored by facility ID, not by its display number, so the choice remains stable across turns. When multiple clinics match, the patient chooses a clinic before being asked for a date.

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

See [Local LLM Performance Baseline](../../performance/medchat_local_llm_performance_baseline.md) for the comparison and metric definitions.

## 8. Known coverage gaps

The latest source-labelled run shows useful remaining work:

- The test phrase asking for today's date was routed to AI. The current date/time patterns do not yet cover every natural-language variation.
- The doctor-availability rule now recognizes direct Indonesian phrasing such as `ada dokter umum hari ini` and `besok ada dokter nggak?`; continue adding negative and mixed-language examples to prevent false positives.
- The request asking which specialties are available was routed through the doctor-availability NLU path, but there is not yet a dedicated `LIST_AVAILABLE_SPECIALTIES` intent/service response. A non-empty clarification response must not be treated as proof that a specialty catalogue was returned.
- Calendar-week and calendar-month ranges (`minggu ini/depan`, `bulan ini/depan`, `this/next week`, and `this/next month`) are extracted and searched day by day. Responses show the nearest available date and list other dates with availability; clinic selection is requested only when multiple facilities match. Month boundaries handle year rollover and variable month lengths.
- The seeded healthcare schedule fixture currently ends on 31 December 2026. A January 2027 query can therefore return no availability until future schedules are added; this is a data-coverage result, not a month-parser failure.
- Facility discovery is not yet implemented as a separate route. A general facility-list question must list all registered facilities without inheriting the current specialty/date; a specialty-qualified facility question must list matching facilities only, without doctor schedules. Do not reuse the doctor-availability schedule response for either request.
- Intent rules are pattern-based and can miss paraphrases, punctuation, or mixed-language phrasing.
- The current test set needs stronger semantic assertions for doctor/specialty/date results; non-empty response validation alone is insufficient.

## 9. Next development priorities

1. Add explicit rules and tests for the phrases that currently fall through to AI, starting with `ada dokter umum hari ini` and common current-date variants.
2. Add a dedicated list-available-specialties intent backed by the healthcare data/service layer.
3. Extend date interpretation for weekday follow-ups within an already selected range and arbitrary explicit date ranges.
4. Add separate facility-discovery intent/service behavior for an unfiltered facility list and a specialty-filtered facility list, without schedule output.
5. Add NLU unit tests for positive matches, negative matches, ambiguity, missing entities, English/Indonesian, and mixed-language input.
6. Strengthen benchmark validators to check expected intent and meaningful domain output, not only non-empty response text.
7. Keep AI as a safe fallback when rules cannot confidently handle the request.

## Related documentation

- [Django Backend Guide](README.md)
- [Healthcare Domain Guide](HEALTHCARE.md)
- [Backend Architecture](../ARCHITECTURE.md)
- [Project Overview](../../PROJECT_OVERVIEW.md)
- [Development Roadmap](../../DEVELOPMENT_ROADMAP.md)
- [Performance Baseline](../../performance/medchat_local_llm_performance_baseline.md)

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
## 11. Five-class ML intent model and runtime alignment (8 December 2026)

The supervised ML dataset and training script currently use five labels:

- `GREETING`
- `DATE_TIME`
- `FIND_AVAILABLE_DOCTORS`
- `AI_REQUIRED`
- `OUT_OF_CONTEXT`

The runtime `Intent` enum was updated to include `AI_REQUIRED` and `OUT_OF_CONTEXT` after a classification-to-enum mismatch caused response tests to fail. Following that correction, the user's AI response test run completed without the classification exception. Keep the label strings, enum values, dataset labels, and coordinator routing behavior aligned whenever the intent taxonomy changes.

The latest recorded classifier evaluation is 50 correct predictions from 50 held-out examples (100.00%), with 293 training examples and 10 evaluation examples per intent. The training script's expected accuracy threshold is 90%. This is a result on the current fixed evaluation set only. Continue validating on novel real-world utterances; do not infer generalization or production readiness from this score alone.

The coordinator should preserve the NLU-first design: deterministic intents and healthcare service operations should return without loading/calling the AI responder; only messages requiring generated content should invoke the responder factory. The mobile app was successfully tested from a physical phone against the development backend, with the user reporting very responsive interactions. This is qualitative feedback, not a benchmark measurement.

### Console diagnostics

The preferred development console output identifies the incoming question and the response source. Incoming question lines use light cyan/blue; `[NLU]` reply labels use green; `[AI]` reply labels use yellow; errors use red. The concise response timing format is `[CHAT] [NLU] Reply in 0.03 secs` or `[CHAT] [AI] Reply in ... secs` (the numeric value is illustrative, not a performance target). The previous request-received line is replaced by a question line, and the verbose history-prepared, coordinated-response-generated, and message-exchange-completed lines are removed from the preferred display.


## 12 December 2026 — Durable chat synchronization and persistent reply association

The Flutter client now has a chat-specific `ChatSyncService` that processes pending USER messages and conversation-deletion tombstones sequentially. It is invoked during chat initialization, connectivity restoration, app resume, and relevant chat operations. A failed earlier message stops the current message-queue pass so later messages do not overtake it. The queue is persisted locally and can resume when the chat initializes after an app restart; this is not a continuously scheduled background worker while the application is terminated. Network connectivity is only a trigger, and the Django API remains authoritative for successful synchronization.

The message contract also includes persistent response pairing. Django `Message.reply_to` is a nullable self-referencing foreign key assigned to the originating USER message when an ASSISTANT response is created. The serializer exposes the related UUID as read-only API data. Flutter resolves that UUID to the stable local USER message identity and stores it in Drift schema v7. The message list uses the persisted relationship to keep responses paired after offline synchronization and application restart; legacy messages without the field retain the compatibility fallback. See [Persistent Reply Association](../../CHAT_MESSAGE_REPLY_ASSOCIATION.md) and [Chat Message Idempotency](../../CHAT_MESSAGE_IDEMPOTENCY.md).

## Current context-aware healthcare tasks (17 December 2026)

The coordinator now supports two deterministic task families: doctor availability and pharmacy opening hours. The context resolver uses the persisted conversation pending-action state to continue a task, merge explicitly supplied entities, and switch when a new task is detected. The first implementation includes task timestamps/expiration, reset detection, and provenance for doctor entities. It remains an initial slice rather than a complete general workflow engine.

### Doctor availability follow-ups

- `Besok ada dokter jantung?` starts a doctor-availability task with Cardiology and the resolved date.
- `Kalau Jumat?` retains Cardiology and changes the date.
- A new explicit specialty can replace the previous specialty while retaining other valid doctor-task values.

### Pharmacy opening hours

- `Apotek buka jam berapa?` switches the active task to pharmacy hours and queries the configured pharmacy directory.
- `Kalau hari Minggu?` retains the pharmacy task and changes the requested weekday/date.
- A new doctor-availability request switches back to the doctor task.
- The pharmacy service reads `AppSetting` key `pharmacy_directory`; no pharmacy model or migration is introduced in this MVP.
- Missing configuration produces an unavailable-data response. The coordinator must not invent opening hours.

The seeded pharmacy directory contains fictional demonstration records only. See [Pharmacy Data Setup](PHARMACY_DATA_SETUP.md) for the seed command, JSON structure, limitations, and focused test commands. Pharmacy selection by name, live open-now queries, holiday overrides, and overnight intervals remain outside the current implementation.

### Focused verification snapshot

On 16 December 2026, the developer reported 9 passing tests for `apps.chat.tests.test_pharmacy_context_switching` and 2 passing tests for `apps.healthcare.test_pharmacy_services`. Manual testing also confirmed doctor follow-up date retention, doctor-to-pharmacy switching, pharmacy weekday follow-up, and switching back to doctor availability. This is a focused verification snapshot, not a claim that the full backend suite was run.


### Next-available doctor follow-ups and Indonesian phrasing (17 December 2026)

Doctor availability responses now keep the canonical specialty identifier for database queries while carrying a separate `specialty_label` for user-facing wording. For example, `dokter jantung` is queried as `Cardiology` but remains `dokter jantung` in Indonesian responses. When no doctor is available, the response leads with a human-readable date, for example: `Maaf, untuk tanggal 18 Desember 2026, tidak ada dokter jantung yang tersedia.` The clarification for an unspecified specialty is `Anda ingin bertemu dokter umum atau spesialis?`.

The deterministic `FIND_NEXT_AVAILABLE_DOCTOR` intent handles explicit questions such as `Jadi dokter jantung adanya kapan?`. In an existing completed doctor-availability task, the coordinator retains the specialty and facility, then searches dates after the previously checked date and returns the earliest date with available intervals. The previous date is not reused as a fixed query date. Availability remains sourced from `get_available_doctors`; neither NLU nor the response formatter invents a schedule. Regression tests cover the exact Indonesian follow-up, specialty label preservation, date formatting, and the clarification wording.

## Conversational appointment routing — 17 December 2026

The coordinator includes a feature-scoped appointment interaction path in addition to doctor-availability routing:

- Booking intent returns a compact Booking-button marker for Flutter to open the existing appointment dialog.
- Cancellation intent returns a cancellation-options marker. The message API resolves active appointment records and returns structured choices.
- Booking and cancellation outcomes are persisted as separate appointment event messages/cards; earlier conversation events are not rewritten.
- The standalone booking entry point and Ongoing appointment views remain supported.

A current language-coverage gap remains: `saya mau batalkan` is recognized, but `saya mau batalin booking` currently falls through to doctor selection. Informal Indonesian and mixed-language cancellation phrases need additional patterns and regression tests. Cancellation classification must take precedence over doctor-selection routing when both patterns could match.
