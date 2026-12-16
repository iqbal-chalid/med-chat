# Training and Evaluation

## Overview

The ML training workflow is separate from Django's runtime request handling. Training is performed offline from labeled CSV examples. The resulting serialized model is saved as a Joblib artifact for later loading by the application.

Current pipeline:

```text
intents.csv
    |
    v
TF-IDF vectorization
    |
    v
Logistic Regression
    |
    v
Trained classification pipeline
    |
    +---- evaluate against evaluation.csv
    |
    v
models/intent_classifier.joblib
```

## Workspace layout

The current `train.py` resolves paths relative to its own file:

```text
apps/chat/nlu/ml/
├── train.py
├── dataset/
│   ├── intents.csv
│   └── evaluation.csv
└── models/
    └── intent_classifier.joblib
```

Required CSV columns:

- `text`: the user message;
- `intent`: one of the expected uppercase intent labels.

## Dependencies

The current environment has been tested with:

```text
scikit-learn==1.9.1
```

The script also imports `joblib`, which is installed as a scikit-learn dependency. `colorama` is optional and is used only for colored terminal output; the script has a fallback when it is not installed.

Install the classifier dependency in the active virtual environment if it is not already present:

```cmd
py -m pip install scikit-learn==1.9.1
```

Verify the installation:

```cmd
py -c "import sklearn; print(sklearn.__version__)"
```

## Model configuration

The current training script uses a scikit-learn `Pipeline` with two steps.

### TF-IDF vectorizer

| Parameter | Value |
|---|---|
| `lowercase` | `True` |
| `strip_accents` | `None` |
| `ngram_range` | `(1, 2)` |
| `min_df` | `1` |
| `sublinear_tf` | `True` |

Unigrams and bigrams allow the model to use individual words and two-word sequences as features.

### Logistic Regression

| Parameter | Value |
|---|---|
| `max_iter` | `1000` |
| `random_state` | `42` |

The model is trained on the full `intents.csv` dataset. The evaluation set is not used to fit the model.

## Dataset validation performed by `train.py`

Before training, the script checks:

- both CSV files exist;
- both contain `text` and `intent` columns;
- no row has an empty text or intent;
- all five expected intent labels are present;
- no unexpected intent labels are present;
- no duplicate normalized text exists within either dataset;
- no normalized text appears in both training and evaluation datasets.

Text normalization for duplicate/leakage checks lowercases text and collapses consecutive whitespace. It does not perform semantic deduplication, translation detection, or typo normalization.

If training/evaluation leakage is detected, the script stops with an error rather than reporting a potentially misleading score.

## Run training and evaluation

From the ML directory, with the backend virtual environment activated:

```cmd
py train.py
```

The script:

1. loads and validates both datasets;
2. prints dataset sizes and per-intent distributions;
3. trains the TF-IDF + Logistic Regression pipeline using all training examples;
4. predicts the evaluation examples;
5. prints accuracy and a per-example results table;
6. prints precision, recall, F1-score, and the confusion matrix;
7. saves the fitted pipeline to `models/intent_classifier.joblib`.

The script prints whether the expected accuracy threshold has been achieved. The current threshold is 90%. This threshold is a development signal, not a production acceptance guarantee.

## Metrics

- **Accuracy:** number of correct evaluation predictions divided by the number of evaluation examples.
- **Precision:** among examples predicted as an intent, the proportion that truly belong to that intent.
- **Recall:** among examples belonging to an intent, the proportion correctly identified.
- **F1-score:** harmonic mean of precision and recall.
- **Confusion matrix:** counts of expected-versus-predicted labels for each class.
- **Confidence:** the largest class probability returned by the model for that example.

Confidence is displayed for inspection, but it is not a measure of model accuracy and is not necessarily calibrated.

## Current recorded result

The latest user-verified run reported:

```text
Training examples   : 293
Evaluation examples : 50
Total intents       : 5

Accuracy            : 100.00% (50/50 passed)
Expected accuracy   : 90%
```

The classification report showed precision, recall, and F1-score of 1.00 for all five classes on this 50-example evaluation set.

This result means that the trained model classified the current 50 evaluation examples correctly. It does not establish performance on all possible user messages. Expand the evaluation set with new, independently written examples over time.

## Model artifact

The output is:

```text
models/intent_classifier.joblib
```

The saved object is the fitted scikit-learn pipeline, including the vectorizer and classifier. It should be loaded with compatible scikit-learn/joblib versions. Treat serialized model files as trusted application artifacts; do not load arbitrary untrusted Joblib files.
## 8 December 2026 recorded run

The latest user-reported run used 293 training examples and 50 evaluation examples across five classes. The evaluation set was balanced at 10 examples per class and the classifier predicted all 50 correctly (100.00%), exceeding the configured 90% expected threshold.

This is a fixed-set development result, not a guarantee for future or naturally occurring user input. In particular, confidence values may be low or moderate even when the current evaluation predictions are correct; do not interpret the confidence score as calibrated correctness probability. The next evaluation should include fresh utterances that were not used to train or tune the model. Preserve the script's duplicate and train/evaluation leakage checks.

## Conversation context manager status (16 December 2026)

The initial backend implementation now supports doctor-availability and pharmacy-hours task continuation, partial entity updates, task switching, reset detection, task timestamps/expiration, and doctor-entity provenance. Manual testing confirmed doctor date follow-ups, pharmacy weekday follow-ups, doctor-to-pharmacy switching, and switching back to doctor availability. The developer reported 9 passing context-switching tests and 2 passing pharmacy-service tests. Broader task coverage and lifecycle behavior remain in progress. See [Conversation Context Manager Next Phase](../../../../CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md) for the design, boundaries, examples, and acceptance tests.
