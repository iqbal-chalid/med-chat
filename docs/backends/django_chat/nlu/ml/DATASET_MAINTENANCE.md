# Dataset Maintenance

## Dataset roles

MedChat uses two separate CSV datasets:

| File | Purpose | Used to fit the model? |
|---|---|---|
| `dataset/intents.csv` | Labeled examples from which the classifier learns | Yes |
| `dataset/evaluation.csv` | Fixed, held-out examples used to measure classification performance | No |

Both files use the same schema:

```csv
text,intent
"Halo","GREETING"
"What is today's date?","DATE_TIME"
"Is a cardiologist available?","FIND_AVAILABLE_DOCTORS"
"What causes anemia?","AI_REQUIRED"
"How do I make pancakes?","OUT_OF_CONTEXT"
```

Each row must contain a non-empty message and one valid uppercase intent label.

## Labeling principles

Choose the label based on the intended MedChat handling path, not on sentence length, wording style, or perceived difficulty.

### GREETING

Use for greetings and conversational openings.

Examples:

- `Halo`
- `Good morning, assistant.`
- `Hi MedChat, are you there?`

A message that contains a greeting followed by a substantive healthcare question may need a more specific intent or a future multi-intent design. Do not automatically label every message beginning with “Hi” as `GREETING`.

### DATE_TIME

Use for questions asking for the current date, time, or weekday.

Examples:

- `Tanggal berapa hari ini?`
- `What time is it now?`
- `Which weekday is it today?`

### FIND_AVAILABLE_DOCTORS

Use for requests to find doctors, specialties, consultation schedules, or appointment availability.

Examples:

- `Apakah dokter mata praktik hari ini?`
- `Can I see a cardiologist this week?`
- `Which doctors are available this afternoon?`

### AI_REQUIRED

Use for healthcare-related informational questions that should be answered by Gemma.

Examples:

- questions about diseases and their causes;
- symptoms and common warning signs;
- how body systems or organs function;
- vaccines and immune responses;
- general information about medications and treatments.

Do not label unrelated general knowledge as `AI_REQUIRED` merely because the question asks for an explanation.

### OUT_OF_CONTEXT

Use for requests outside MedChat's healthcare scope.

Examples:

- general astronomy questions;
- cooking instructions;
- sports rules;
- unrelated mathematics or travel recommendations;
- general device or technology support.

## Writing useful examples

Include natural variation:

- Indonesian and English;
- formal and informal wording;
- short and long messages;
- different sentence structures;
- common synonyms;
- realistic spelling and punctuation variations.

Prefer examples that represent how a user might actually speak to MedChat. Avoid generating many near-identical sentences that differ only by one word.

For a known weakness, add contrastive examples from neighboring classes. For example, distinguish a medical question about the immune system (`AI_REQUIRED`) from a general astronomy question (`OUT_OF_CONTEXT`).

## Data quality rules

1. Every row must have the correct intent label.
2. Do not duplicate normalized messages within the same CSV.
3. Do not put the same normalized message in both training and evaluation datasets.
4. Do not move an evaluation example into training and leave that same example in evaluation.
5. Keep the evaluation set held out from model fitting.
6. When replacing an evaluation example, use a genuinely new question, not a superficial rewording of an existing training example.
7. Review ambiguous examples before adding them. A mislabeled example teaches the classifier the wrong boundary.

The training script automatically checks exact normalized duplicates and train/evaluation overlap. It cannot determine whether a label is semantically correct or whether two different sentences express essentially the same meaning; those require review.

## Class distribution

The training classes do not have to be perfectly balanced. The latest counts are:

- `AI_REQUIRED`: 74
- `DATE_TIME`: 41
- `FIND_AVAILABLE_DOCTORS`: 47
- `GREETING`: 40
- `OUT_OF_CONTEXT`: 91

The evaluation set currently has 10 examples per class. Maintain a useful spread of examples per intent, but prioritize meaningful coverage and correct labels over equal counts for their own sake.
## 8 December 2026 dataset snapshot

The recorded training distribution is 293 examples across five labels: `AI_REQUIRED` (74), `DATE_TIME` (41), `FIND_AVAILABLE_DOCTORS` (47), `GREETING` (40), and `OUT_OF_CONTEXT` (91). The evaluation set contains 50 examples, with 10 per label. These are the latest reported counts for this development iteration; update this snapshot whenever the CSV datasets change.

Continue to add new evaluation utterances rather than reusing training examples. When an evaluation example is moved into the training dataset after a failure, replace it with a new independently written evaluation case so the evaluation set remains unseen.

## Conversation context manager status (16 December 2026)

The initial backend implementation now supports doctor-availability and pharmacy-hours task continuation, partial entity updates, task switching, reset detection, task timestamps/expiration, and doctor-entity provenance. Manual testing confirmed doctor date follow-ups, pharmacy weekday follow-ups, doctor-to-pharmacy switching, and switching back to doctor availability. The developer reported 9 passing context-switching tests and 2 passing pharmacy-service tests. Broader task coverage and lifecycle behavior remain in progress. See [Conversation Context Manager Next Phase](../../../../CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md) for the design, boundaries, examples, and acceptance tests.
