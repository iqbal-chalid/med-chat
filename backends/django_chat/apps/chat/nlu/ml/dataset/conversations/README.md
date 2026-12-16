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

## Next planned phase: Conversation Context Manager

The next planned phase is to add a reusable backend context manager for task continuation, entity updates, topic switching, explicit reset, and context expiration. This is planned work, not implemented functionality. See [Conversation Context Manager Next Phase](../../../../../../../../docs/CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md) for the design, boundaries, examples, and acceptance tests.
