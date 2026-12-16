# MedChat Multilingual Conversation NLU Datasets

The canonical training/evaluation pair combines English, Indonesian, and mixed-language (code-switched) conversations:

- `multilingual_train.json`
- `multilingual_evaluation.json`

Each record contains:

- `conversation_id`: unique within its split.
- `language`: `en`, `id`, or `mixed`; evaluation metadata only, not a model feature.
- `context`: preceding conversation turns, each with `role` and `content`.
- `message`: the latest user message being classified.
- `intent`: the language-independent intent label.

## Intent definitions

- `GREETING`: greetings and conversation openers.
- `DATE_TIME`: current date, time, weekday, or nearby calendar-date questions.
- `FIND_AVAILABLE_DOCTORS`: finding doctors, specialties, or doctor availability.
- `AI_REQUIRED`: in-scope healthcare or clinic-administration questions needing a generated explanation rather than a deterministic handler.
- `OUT_OF_CONTEXT`: requests unrelated to MedChat's healthcare and clinic-administration scope.

The label applies to the latest user message. `context` contains preceding turns only. Include short follow-ups such as “Besok please” with their prior dialogue so the model learns context-dependent intent.

## Evaluation discipline

- Training and evaluation conversation IDs must be disjoint.
- Keep evaluation data held out; do not train on it before measuring performance.
- Review metrics separately for English, Indonesian, and mixed-language examples.
- Add human-reviewed examples from real conversations, especially where code-switching or context changes the interpretation.
- Do not automatically treat model predictions as ground-truth labels.

## Conversation context manager status (16 December 2026)

The initial backend implementation now supports doctor-availability and pharmacy-hours task continuation, partial entity updates, task switching, reset detection, task timestamps/expiration, and doctor-entity provenance. Manual testing confirmed doctor date follow-ups, pharmacy weekday follow-ups, doctor-to-pharmacy switching, and switching back to doctor availability. The developer reported 9 passing context-switching tests and 2 passing pharmacy-service tests. Broader task coverage and lifecycle behavior remain in progress. See [Conversation Context Manager Next Phase](../../../../../../../../docs/CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md) for the design, boundaries, examples, and acceptance tests.
