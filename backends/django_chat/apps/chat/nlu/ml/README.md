# MedChat Conversation-Based NLU Dataset

This is the canonical conversation-based dataset for MedChat's NLU intent classifier.

## Structure

```text
dataset/
└── conversations/
    ├── en/
    │   ├── conversations.json
    │   └── evaluation.json
    └── id/
        ├── conversations.json
        └── evaluation.json
```

Each record contains `conversation_id`, `context`, `message`, and `intent`. The classifier predicts the intent of the latest user message, using the previous dialogue turns in `context` as additional features. An empty context represents a standalone message.

## Dataset size

| Language | Training | Evaluation | Intents |
|---|---:|---:|---:|
| English | 120 | 30 | 5 |
| Indonesian | 120 | 30 | 5 |

Each split contains examples for `GREETING`, `DATE_TIME`, `FIND_AVAILABLE_DOCTORS`, `AI_REQUIRED`, and `OUT_OF_CONTEXT`.

## Important

- `conversations.json` is the training set.
- `evaluation.json` is held out for evaluation. Do not move evaluation records into training just to improve the reported score.
- Conversation IDs must be unique within each file and must not overlap between training and evaluation.
- These are initial seed datasets, not proof of production-level accuracy. Add representative, real-world phrasing and multi-turn follow-ups as the product is tested.
- Keep intent names consistent with MedChat's runtime intent handlers.

Run training from `apps/chat/nlu/ml/` after placing this folder at `apps/chat/nlu/ml/dataset/conversations/`:

```bash
py train.py --language en
py train.py --language id
py train.py --language all
```
