# MedChat NLU Intent Model

## Purpose

The classifier assigns each incoming message to one of five high-level intent classes. These labels are intended to help MedChat choose the appropriate processing path:

- handle a simple request directly in Django;
- escalate a healthcare-information request to Gemma;
- or reject a request that is outside MedChat's healthcare scope.

The classifier predicts an intent label. It does not itself execute the requested operation, query healthcare records, generate a medical answer, or decide whether a medical response is clinically appropriate.

## Intent definitions

| Intent | Meaning | Intended processing path |
|---|---|---|
| `GREETING` | A greeting or conversational opening, such as “Hello” or “Halo, apa kabar?” | Direct response |
| `DATE_TIME` | A request for the current date, time, or weekday | Direct response using the application's date/time source |
| `FIND_AVAILABLE_DOCTORS` | A request to find doctors, specialties, or appointment availability | Django healthcare service / deterministic business logic |
| `AI_REQUIRED` | A healthcare-related informational question that needs a natural-language explanation, such as diseases, symptoms, body functions, vaccines, or medication information | Escalate to Gemma |
| `OUT_OF_CONTEXT` | A request unrelated to MedChat's healthcare scope, such as general astronomy, cooking, sports rules, or unrelated technology questions | Out-of-scope response |

## Important boundaries

### `AI_REQUIRED` is not the same as diagnosis

This label means that the request needs the AI response path. It does not authorize Gemma to diagnose a person, prescribe medication, or replace a qualified healthcare professional. The Gemma system prompt and application safety rules remain responsible for those boundaries.

### `OUT_OF_CONTEXT` is about application scope

A question can be scientifically or technically related to health without being a request for medical information. Conversely, a question about a disease, symptom, medication, vaccine, or body function may be within MedChat's scope and should normally be labeled `AI_REQUIRED`.

The label must follow the intended MedChat scope, not whether the question is easy or difficult for a language model.

### Classifier confidence is not correctness

The probability shown by `predict_proba` is the model's estimated preference among the classes. It is not a calibrated probability that the prediction is correct. A low or high confidence value must not be interpreted as a correctness guarantee.

A production confidence threshold and low-confidence handling policy must be evaluated separately using representative unseen data.

## Current class distribution

The latest recorded training dataset contains:

| Intent | Training examples |
|---|---:|
| `AI_REQUIRED` | 74 |
| `DATE_TIME` | 41 |
| `FIND_AVAILABLE_DOCTORS` | 47 |
| `GREETING` | 40 |
| `OUT_OF_CONTEXT` | 91 |
| **Total** | **293** |

The evaluation dataset contains 10 examples per intent (50 total). The training set is intentionally not required to have equal class counts; add examples based on observed coverage gaps and data quality.

## Future extension

If a new intent is introduced, update all relevant parts together:

1. the intent definition in this document;
2. the training CSV;
3. the evaluation CSV;
4. the expected-label set in `train.py`;
5. any classifier-to-runtime mapping and tests.

Do not add a new class only to one CSV. The current training script requires all five configured classes in both datasets.
## Runtime label alignment (8 December 2026)

The runtime `Intent` enum was expanded to include `AI_REQUIRED` and `OUT_OF_CONTEXT` after response tests exposed a missing enum-label mismatch. The five classifier labels must remain identical across the training CSV, evaluation CSV, model output, runtime enum, and coordinator mapping. A successful evaluation run does not by itself prove that every runtime path is correctly mapped; retain integration tests for each label.

## Conversation context manager status (16 December 2026)

The initial backend implementation now supports doctor-availability and pharmacy-hours task continuation, partial entity updates, task switching, reset detection, task timestamps/expiration, and doctor-entity provenance. Manual testing confirmed doctor date follow-ups, pharmacy weekday follow-ups, doctor-to-pharmacy switching, and switching back to doctor availability. The developer reported 9 passing context-switching tests and 2 passing pharmacy-service tests. Broader task coverage and lifecycle behavior remain in progress. See [Conversation Context Manager Next Phase](../../../../CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md) for the design, boundaries, examples, and acceptance tests.
