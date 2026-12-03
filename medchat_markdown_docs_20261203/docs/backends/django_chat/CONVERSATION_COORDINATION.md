# Conversation Coordination and Deterministic NLU

**Status:** Implemented first version; rule and entity coverage is still being expanded.  
**Last updated:** 3 December 2026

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

See [Local LLM Performance Baseline](../../performance/medchat_local_llm_performance_baseline.md) for the comparison and metric definitions.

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
- [Healthcare Domain Guide](HEALTHCARE.md)
- [Backend Architecture](../ARCHITECTURE.md)
- [Project Overview](../../PROJECT_OVERVIEW.md)
- [Development Roadmap](../../DEVELOPMENT_ROADMAP.md)
- [Performance Baseline](../../performance/medchat_local_llm_performance_baseline.md)
