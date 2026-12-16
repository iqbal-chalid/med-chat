# MedChat NLU: ML Intent Classification

This documentation describes the machine-learning intent-classification training workflow used during MedChat NLU development.

It covers the current five-intent classifier, its CSV datasets, the training/evaluation script, and the agreed method for improving coverage by turning failed evaluation cases into training examples while replacing them with new unseen evaluation cases.

> **Scope:** These documents describe the standalone ML intent-classification training work. They do not claim that the new five-intent classifier has already been integrated into the Django `NLUEngine` or `ConversationCoordinator`. Runtime integration is a separate step.

## Documents

- [Intent Model](INTENT_MODEL.md) — the five intent labels, their meaning, and intended handling.
- [Training and Evaluation](TRAINING_AND_EVALUATION.md) — setup, files, model configuration, execution, and reported metrics.
- [Dataset Maintenance](DATASET_MAINTENANCE.md) — CSV format, labeling guidance, examples, and data quality rules.
- [Continuous Improvement Workflow](CONTINUOUS_IMPROVEMENT.md) — the failure-driven process for expanding coverage without evaluation leakage.

## Current baseline

The latest recorded local run uses:

| Item | Current value |
|---|---:|
| Training examples | 293 |
| Evaluation examples | 50 |
| Intent classes | 5 |
| Evaluation distribution | 10 examples per intent |
| Correct evaluation predictions | 50 / 50 |
| Recorded accuracy | 100.00% |
| Model | TF-IDF + Logistic Regression |

This is a successful result on the current fixed 50-example evaluation set. It is not a guarantee of 100% accuracy on unseen real-world messages. Continue adding new, independently written evaluation cases.

## Current ML workspace

The training script expects this layout relative to its own directory:

```text
apps/chat/nlu/ml/
├── train.py
├── dataset/
│   ├── intents.csv
│   └── evaluation.csv
└── models/
    └── intent_classifier.joblib
```

The script creates `models/` when saving the trained model. Keep the CSV files in the expected `dataset/` directory and preserve the filenames unless the script is intentionally changed.
## 8 December 2026 verification note

The latest recorded training run reported 293 training examples, 50 evaluation examples, five intent classes, and 50/50 correct evaluation predictions (100.00%). The expected development threshold remains 90%. The class distribution and result are recorded in [Intent Model](INTENT_MODEL.md) and [Training and Evaluation](TRAINING_AND_EVALUATION.md).

The model result is limited to the current fixed evaluation set. Add independently authored evaluation utterances from realistic mobile usage and retain the leakage checks before using the score as evidence of improved generalization. The runtime enum was also updated to recognize `AI_REQUIRED` and `OUT_OF_CONTEXT`; keep runtime mappings synchronized with the model's class labels.

## Conversation context manager status (16 December 2026)

The initial backend implementation now supports doctor-availability and pharmacy-hours task continuation, partial entity updates, task switching, reset detection, task timestamps/expiration, and doctor-entity provenance. Manual testing confirmed doctor date follow-ups, pharmacy weekday follow-ups, doctor-to-pharmacy switching, and switching back to doctor availability. The developer reported 9 passing context-switching tests and 2 passing pharmacy-service tests. Broader task coverage and lifecycle behavior remain in progress. See [Conversation Context Manager Next Phase](../../../../CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md) for the design, boundaries, examples, and acceptance tests.
