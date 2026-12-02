# MedChat — Development Roadmap

This roadmap distinguishes verified work from proposed architecture. It records the implementation state reached for the current development submission; future platform capabilities remain explicitly separated from delivered behavior.

## Completed foundation

### Project and Flutter client

- Flutter app structure, GoRouter navigation, and persistent bottom navigation.
- Chat, Ongoing, Actions, and Profile destinations.
- Demo and Account authentication modes.
- Cubit-based state management.
- Drift local persistence and remote Django chat repository abstraction.
- Dio networking, JWT token storage, and account chat integration.
- Multi-session conversation history, session selection, new-session creation, and individual session deletion.
- Per-conversation sending state and protection against stale asynchronous selection results.
- Typing indicator, responsive message list, and transient conversation-specific AI error display with expandable technical details.
- A2UI/GENUI exploration, DoctorCard, UI Playground, and separate Widgetbook app.

### Django authentication and chat

- Django/DRF modular-monolith service.
- Built-in Django User credentials mapped to application Account/AuthIdentity; no custom Django User model.
- SimpleJWT login and refresh endpoints.
- Account-scoped Conversation and Message APIs.
- USER/ASSISTANT/SYSTEM message roles and backend ownership restrictions.
- Sequential per-account conversation session numbers and initial title generation.
- `BaseResponder`, `SimpleResponder`, and local `GemmaResponder` integration.

### Local AI integration

- Gemma 4 E2B imported and served locally through LiteRT-LM.
- Django calls the local OpenAI-compatible inference endpoint; Flutter calls Django only.
- Provider/model/URL/timeout/system prompt are configured through Django settings and environment variables.
- Django supplies dynamic `Asia/Jakarta` date/time context to Gemma.
- Availability requests use Gemma for intent extraction and response wording, while Django's healthcare service supplies the authoritative availability data.

### Healthcare domain foundation

- `apps.healthcare` includes HealthcareFacility, Department, Doctor, DoctorAssignment, MedicalSpecialty, DoctorSchedule, and Appointment models.
- Medical specialties are normalized into a separate table and referenced by DoctorAssignment.
- Admin registrations support facility, department, doctor, assignment, specialty, schedule, and appointment management.
- `seed_healthcare` creates 3 facilities, 11 departments, 10 doctors, assignments, and schedules for 1 November–31 December 2026.
- Availability service filters doctors by specialty/facility/date and accounts for confirmed appointments.
- Availability service and model behavior have 10 passing healthcare tests.

### Calendar context

- Django calculates current date/time and Monday–Sunday ranges for this week and next week using `Asia/Jakarta`.
- The context function was checked in Django shell and returned correct boundaries for 1 December 2026.
- **Known unresolved issue:** mobile testing still showed Gemma answering a next-week calendar question incorrectly. Context injection is implemented, but reliable date answers are not yet guaranteed. Deterministic date-question handling in Django is the recommended next improvement.

### Performance baseline and AI response evaluation

- Local LiteRT-LM CPU/GPU/thread/speculative-decoding experiments are recorded in `docs/performance/medchat_local_llm_performance_baseline.md`.
- The recorded default CPU configuration produced the best measured decode speed in those experiments.
- No permanent runtime tuning change was selected.
- A development AI response integration/evaluation runner exercises named conversation cases and optional validations against the configured responder.
- The runner uses Python `unittest.TestCase` so Healthcare ORM queries can use the configured application database and its injected development data; it is separate from Django's isolated unit/API test suite.
- Selected-case progress displays the current position within the selected subset (for example, `(2 of 4)`) while preserving original case numbers.
- The runner reports CPU, logical processor count, RAM, detected GPU, and OS so results can be compared across machines.
- Per-case performance reporting includes total duration, inference duration, provider-reported input/output/total tokens, and average output tokens per second, plus average and aggregate rows.
- Token usage is only meaningful when the responder captures provider usage metadata and accumulates usage across every inference call in a multi-call response path. Missing provider usage is shown as `N/A`.
- Application-level response throughput is kept distinct from LiteRT-LM's raw prefill/decode benchmark metrics.

## Verification snapshot

Recorded results from the current development work:

| Check | Result |
|---|---|
| `python manage.py check` | No issues reported |
| `python manage.py seed_healthcare` | 3 facilities, 11 departments, 10 doctors created/updated |
| `python manage.py test apps.healthcare` | 10 tests passed |
| `python manage.py test` | 35 tests passed |
| `build_datetime_context()` in Django shell | Correct calendar boundaries for 1 December 2026 |
| Mobile calendar question test | Incorrect Gemma date answer still observed; unresolved |

Rerun the checks against the exact submission checkout. The results above are not a substitute for CI or production validation.

## Current stage and next priorities

### 1. Continue AI response evaluation across hardware

- Run the same named test cases with a fixed model, system prompt, and inference configuration on each target machine.
- Record the hardware report and per-case input/output token counts alongside inference duration and output throughput.
- Compare token usage separately from speed; a faster run is not necessarily more token-efficient.
- Confirm provider usage metadata is present and accumulated across multi-call responder paths before relying on token totals.

### 2. Make calendar answers deterministic

- Add a Django-side handler for exact calendar/date questions such as today, tomorrow, this week, and next week.
- Return dates/ranges calculated by Python rather than asking Gemma to calculate or restate them.
- Add unit tests for Indonesian and English date phrases, week boundaries, year transitions, and timezone behavior.
- Keep the model for natural-language wording only when appropriate; do not let it override computed values.

### 3. Verify live healthcare availability through mobile

- Test specialty extraction for General Practitioner, Cardiologist, Pediatrician, and other seeded specialties.
- Test relative dates and explicit dates.
- Verify facility filtering and confirmed-appointment subtraction.
- Add coverage for ambiguous/missing specialty/date and unsupported specialties.
- Confirm model output never adds doctors or times absent from service data.

### 4. Complete appointment booking

- Decide appointment duration/slot policy.
- Implement availability validation and booking APIs.
- Prevent overlapping confirmed appointments under concurrent requests.
- Add cancellation and appointment history behavior.
- Define idempotency and transaction/concurrency guarantees.

### 5. Stabilize chat request lifecycle

- Define a shared client request ID/idempotency contract.
- Improve failed inference retry behavior after the USER message has already been persisted.
- Evaluate token refresh and expired-session recovery.

### 6. Continue platform implementation incrementally

- Finalize provider-neutral AI response contract.
- Introduce action registry/executor with backend authorization and validation.
- Implement workflow definitions and instances.
- Implement versioned GENUI protocol and Flutter renderer for a limited component catalog.
- Add server-driven branding/theme configuration when needed.

## Deferred topics

- Multi-tenant/customer deployment topology.
- Production healthcare compliance, privacy, and clinical safety.
- Authentication-provider migration/linking and multiple simultaneous providers.
- Broad native widget catalog beyond demonstrated requirements.
- Separate AI microservice; retain the current Django modular-monolith boundary until independent deployment/scaling is justified.

## Documentation

Use the [Documentation Index](README.md) to navigate the project guides and specifications. The [Flutter Client Guide](med_chat/README.md), [Django Backend Guide](backends/django_chat/README.md), and [Healthcare Domain Guide](backends/django_chat/HEALTHCARE.md) describe current implementation details.
