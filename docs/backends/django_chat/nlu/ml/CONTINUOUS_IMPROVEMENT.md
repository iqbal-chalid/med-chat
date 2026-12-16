# Continuous NLU Improvement Workflow

## Agreed development principle

**Every confirmed evaluation failure becomes a candidate training example.**

Rather than guessing which examples the classifier needs, use its mistakes to identify gaps in the training data. Add the failed message to `intents.csv` with its correct expected label, then replace it in `evaluation.csv` with a new, unseen question of the same intent.

This is the agreed repeatable process for improving MedChat's intent-classification coverage.

## Iteration cycle

1. Run `py train.py`.
2. Review the per-example evaluation table.
3. For every `FAIL`, compare `EXPECTED` with `OUTPUT`.
4. Confirm that the expected label is correct according to [Intent Model](INTENT_MODEL.md).
5. Add the failed message to `intents.csv` with the correct expected label.
6. Remove that exact message from `evaluation.csv`.
7. Add a new, independently written evaluation message with the same expected intent.
8. Check that the replacement is not already present in the training dataset.
9. Run `py train.py` again.
10. Record the new dataset sizes and evaluation result.

The evaluation set should remain held out. Do not simply add a failed example to training while leaving it in evaluation; that would contaminate the measurement.

## Why replace the failed evaluation example?

Suppose this evaluation case fails:

```text
Text:     What role does the immune system play in autoimmune diseases?
Expected: AI_REQUIRED
Output:   OUT_OF_CONTEXT
```

The correct action is:

- add the failed message to `intents.csv` with `AI_REQUIRED`;
- remove it from `evaluation.csv`;
- add a different, unseen `AI_REQUIRED` question to `evaluation.csv`.

The training set grows by one. The evaluation set stays the same size and continues to test unseen messages.

This is a form of iterative error analysis and hard-example mining. It improves the dataset using observed model errors.

## Add useful variations, not just memorized duplicates

When a failure exposes a broader language pattern, consider adding a small number of additional examples that express the same intent differently.

For example, if the model fails to recognize an ENT appointment request, useful variations might include:

- `When can I see an ENT specialist?`
- `Is an ear, nose, and throat doctor available this week?`
- `Apakah ada jadwal konsultasi dokter THT besok?`

These should be reviewed for correct labels and should not duplicate existing normalized training or evaluation text.

Do not add large batches of speculative examples without a reason. First address observed failures, then add a few targeted variations where they improve coverage.

## Preserve an honest evaluation

The fixed evaluation set is a stable regression check, but repeatedly using its failures to guide training makes it progressively less independent as a measure of generalization.

To preserve a meaningful test of unseen language:

- retain a record of the original evaluation set and its result as a historical baseline;
- replace training-promoted failures with new unseen evaluation examples;
- periodically create a larger fresh evaluation set that is not used to select training examples;
- include realistic messages from different users, wording styles, and languages;
- avoid tuning only for one small set of 50 questions.

The current 100% result is 50 correct predictions out of 50 for the current evaluation dataset. It is a milestone, not proof of universal accuracy.

## Record each iteration

For reproducibility, record at least:

| Field | What to record |
|---|---|
| Iteration/date | When the run was performed |
| Training examples | Number of rows in `intents.csv` |
| Evaluation examples | Number of rows in `evaluation.csv` |
| Per-intent counts | Distribution in both datasets |
| Accuracy | Correct predictions divided by evaluation examples |
| Failures | Text, expected intent, predicted intent |
| Dataset changes | Examples added, removed, or replaced |

A simple development log can be maintained in a separate Markdown file or commit history. Do not overwrite historical results if they are useful for understanding progress.

## When to change the model

The current development strategy is to improve dataset quality before changing model parameters.

Keep the current TF-IDF and Logistic Regression configuration stable while investigating data errors. Change the algorithm or hyperparameters only when there is a specific hypothesis and a repeatable evaluation method to measure the effect.

## Definition of a successful iteration

An iteration is complete when:

- every failure has been reviewed;
- confirmed failures have been added to training with correct labels;
- promoted evaluation examples have been replaced by unseen examples;
- the script passes its dataset validation checks;
- the new result and remaining failures have been recorded.

A higher score is useful, but the primary goal is reliable intent routing on new user messages—not merely achieving 100% on a small fixed set.
## 8 December 2026 checkpoint

The latest recorded classifier run reached 100.00% (50/50) on the fixed evaluation set, with 293 training examples and 50 evaluation examples. The configured target is 90%. This is a checkpoint, not a reason to stop collecting test cases or to claim perfect intent understanding.

Next, use naturally phrased messages from physical-device testing as candidate evaluation examples, review ambiguous or low-confidence predictions, and add them without contaminating the held-out evaluation set. Prioritize useful language variation and intent-boundary examples over adding near-duplicate sentences merely to increase dataset size. Do not change the confidence threshold solely because this run achieved 100% accuracy.

## Conversation context manager status (16 December 2026)

The initial backend implementation now supports doctor-availability and pharmacy-hours task continuation, partial entity updates, task switching, reset detection, task timestamps/expiration, and doctor-entity provenance. Manual testing confirmed doctor date follow-ups, pharmacy weekday follow-ups, doctor-to-pharmacy switching, and switching back to doctor availability. The developer reported 9 passing context-switching tests and 2 passing pharmacy-service tests. Broader task coverage and lifecycle behavior remain in progress. See [Conversation Context Manager Next Phase](../../../../CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md) for the design, boundaries, examples, and acceptance tests.
