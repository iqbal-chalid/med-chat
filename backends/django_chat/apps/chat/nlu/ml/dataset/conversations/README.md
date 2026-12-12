# MedChat Conversation NLU Datasets

Separate English (`en`) and Indonesian (`id`) datasets.

## Files
- `en/conversations.json`: English training data.
- `en/evaluation.json`: held-out English evaluation data.
- `id/conversations.json`: Indonesian training data.
- `id/evaluation.json`: held-out Indonesian evaluation data.

## Size
Each language has 120 training examples and 30 evaluation examples:
- 24 training and 6 evaluation examples per intent.
- 5 intents per language.

## Intent definitions
- `GREETING`: greetings and conversation openers.
- `DATE_TIME`: current date, time, weekday, or nearby calendar-date questions.
- `FIND_AVAILABLE_DOCTORS`: finding doctors, specialties, or doctor availability.
- `AI_REQUIRED`: in-scope healthcare or clinic-administration questions needing a generated explanation rather than a deterministic handler.
- `OUT_OF_CONTEXT`: requests unrelated to MedChat's healthcare and clinic-administration scope.

The label applies to the latest user message. `context` contains preceding turns only.

## Important notes
- Training and evaluation conversation IDs are disjoint.
- Keep evaluation data held out; do not train on it before measuring performance.
- This is a curated starting dataset, not a guarantee of production accuracy.
- Review misclassifications and add human-reviewed examples from real conversations.
- Do not automatically treat model predictions as ground-truth labels.
- Keep labels aligned with the runtime NLU handlers. In particular, `AI_REQUIRED` is the fallback for in-scope requests not covered by deterministic intents.
