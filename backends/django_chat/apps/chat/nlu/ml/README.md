# MedChat Multilingual Conversation NLU

MedChat uses one shared conversation classifier for English, Indonesian, and code-switched messages. The model predicts the intent of the latest user message using the preceding dialogue turns as context.

## Runtime and training alignment

- Runtime loads `models/conversation_classifier_multilingual.joblib`.
- `NLUEngine.process(message, context=...)` passes recent dialogue context to the classifier.
- The classifier serializes context and the current message in the same format as training.
- Deterministic rules still run first for clear greetings, date/time questions, doctor availability, and clinic hours. The ML model handles rule-unknown messages.
- Word n-grams capture intent phrases; character n-grams improve robustness to spelling variation, loanwords, and mixed Indonesian/English wording.

## Dataset

Canonical files are in `dataset/conversations/`:

- `multilingual_train.json`
- `multilingual_evaluation.json`

Each record contains `conversation_id`, `language` (`en`, `id`, or `mixed`), `context`, `message`, and `intent`. The language field is used for evaluation reporting and is not passed as a model feature. The held-out evaluation set contains English, Indonesian, and mixed-language examples.

The original `en/` and `id/` seed datasets are retained as source data. They are not loaded independently by the training script.

## Train

Run from this directory:

```bash
python train.py
```

Optional paths:

```bash
python train.py --train-file path/to/train.json --evaluation-file path/to/evaluation.json --output models/conversation_classifier_multilingual.joblib
```

The script reports overall accuracy and separate accuracy for English, Indonesian, and mixed-language evaluation examples. Keep evaluation records held out and add human-reviewed examples when production errors are found.

## Intent labels

- `GREETING`
- `DATE_TIME`
- `FIND_AVAILABLE_DOCTORS`
- `AI_REQUIRED`
- `OUT_OF_CONTEXT`

These are language-independent labels. Do not create separate intent taxonomies by language.

## Conversation context manager status (16 December 2026)

The initial backend implementation now supports doctor-availability and pharmacy-hours task continuation, partial entity updates, task switching, reset detection, task timestamps/expiration, and doctor-entity provenance. Manual testing confirmed doctor date follow-ups, pharmacy weekday follow-ups, doctor-to-pharmacy switching, and switching back to doctor availability. The developer reported 9 passing context-switching tests and 2 passing pharmacy-service tests. Broader task coverage and lifecycle behavior remain in progress. See [Conversation Context Manager Next Phase](../../../../../../docs/CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md) for the design, boundaries, examples, and acceptance tests.
