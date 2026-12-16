# MedChat context-manager regression fix

Baseline: `med-chat(20261216-090115).zip`

## Changes

1. **Doctor follow-up retains specialty**
   - In `apps/chat/coordination/coordinator.py`, the completed doctor-task branch now passes `existing_pending_action` when a new availability intent is detected.
   - A follow-up such as `Kalau Jumat?` therefore updates the date while retaining the previous specialty (e.g. Cardiology).

2. **Pharmacy follow-up is not hijacked by a false doctor classification**
   - When pharmacy is the active task, short follow-ups such as `Kalau hari Minggu?` remain in the pharmacy flow unless the user explicitly asks about a doctor / supplies a specialty.
   - A clear new doctor request still switches back to doctor availability.

3. **Regression tests added**
   - Friday follow-up preserves Cardiology and queries the new date.
   - Pharmacy Sunday follow-up stays in pharmacy context even if the NLU classifier incorrectly predicts doctor availability.

## No schema changes

No model, migration, Flutter, or idempotency changes are included.

## Pharmacy data status

The pharmacy-hours response intentionally remains an unavailable-data response. The current project has no verified pharmacy records or opening hours to inject. Do not seed invented hours. Once verified pharmacy details are supplied, they can be loaded through the existing `AppSetting` JSON configuration or represented as dedicated pharmacy records in a later phase.

## Test

Run from `backends/django_chat` in the project's activated virtual environment:

```bat
python manage.py test apps.chat.tests.test_pharmacy_context_switching apps.chat.tests.test_conversation_context_manager apps.chat.tests.test_coordinator_next_available apps.chat.tests.test_coordinator_nlu_context apps.chat.tests.test_doctor_availability_phrasing apps.chat.tests.test_nlu_engine
```

Python compilation succeeded in the packaging environment. Django tests could not be executed here because Django is not installed in this environment; run the command above locally.
