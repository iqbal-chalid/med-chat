# Conversation Context Manager — Implementation and Next Phase

**Status:** Initial implementation verified. The current backend includes generic task-context resolution, entity merging/provenance, task timestamps/expiration, reset detection, and doctor/pharmacy task switching. Broader lifecycle and domain coverage remain future work.

**Last updated:** 17 December 2026

## Purpose

The reusable Django-side context-resolution component is now implemented as `apps.chat.coordination.context_manager.ConversationContextManager`. It helps MedChat understand supported follow-up messages, update explicitly supplied entities, and switch between the currently supported doctor-availability and pharmacy-hours tasks. This document records the broader design and remaining work beyond that first verified slice.

The manager should be domain/task-aware without being permanently tied to doctor availability. Doctor schedules, pharmacy information, appointment booking, and future healthcare capabilities should be able to use the same conversation-context mechanism.

## Core behavior

The context resolver must support these distinct operations:

1. **Continue a task:** preserve the active task and its valid entities when a message is an elliptical follow-up.
2. **Modify a task:** update only entities explicitly supplied or changed by the user; preserve other valid entities.
3. **Switch tasks:** recognize a new topic and make the new task active rather than forcing it into the previous task's context.
4. **Start fresh / clear context:** honor explicit topic changes, cancellation, reset language, and expiration rules.

Examples:

| Conversation turn | Expected active context |
|---|---|
| `Besok ada dokter jantung?` | `DOCTOR_AVAILABILITY`, specialty `Cardiology`, date tomorrow |
| `Kalau Jumat?` | Same task and specialty; date changes to Friday |
| `Kalau dokter umum?` | Same task and date; specialty changes to `General Practice` |
| `Apotek buka jam berapa?` | Switch to a pharmacy-information task; do not carry doctor specialty/date into pharmacy slots |
| `Ada apotek yang buka sekarang?` | Continue the pharmacy task and resolve its opening-hours/availability request |
| `Saya mau tanya hal lain` | Clear or suspend the active task according to the finalized reset policy |

## Context model

Keep three conceptual layers separate:

- **Conversation-level context:** stable conversation metadata such as language preference, recent task references, and context timestamps.
- **Active task context:** the currently active task/intent, its lifecycle status, and the domain-specific parameters required to complete it.
- **Entity/slot values:** normalized values such as specialty, date, facility, pharmacy, and time range, including their provenance and update status.

A task context should be represented as structured data, not as a single free-form summary string. The exact persistence schema is to be designed during implementation; do not assume that the illustrative fields in this document are already stored in the database.

## Entity merge semantics

The merge operation must distinguish:

- **Not mentioned:** retain the previous value when the message is confidently classified as a continuation of the same task.
- **Explicitly changed:** replace the old value with the newly extracted value.
- **Explicitly cleared:** remove the value when the user clearly asks to remove/reset it.
- **Unknown or low-confidence extraction:** do not silently overwrite a valid value; ask a focused clarification when necessary.

Do not use a naive dictionary merge as the complete implementation. It does not capture explicit clearing, confidence, provenance, ambiguity, task boundaries, or expiration.

## Request flow in the current implementation

1. Receive the authenticated message and load the conversation's persisted `pending_action` context.
2. Run NLU for the current message and extract its intent/entities.
3. Resolve whether the message continues, modifies, switches, resets, or leaves the active task unresolved.
4. Merge explicitly extracted non-null entities and record current-message provenance.
5. Validate required slots and ask only for information that is genuinely missing or ambiguous.
6. Invoke the relevant Django domain service when the task is complete.
7. Persist the updated pending-action context and return the response.

The backend remains authoritative. Flutter remains a presentation/client layer and must not implement healthcare intent resolution or context merging.

## Component boundaries

Keep `ConversationContextManager` as a dedicated component rather than continuing to grow special-case logic inside `ConversationCoordinator`.

- `NLUEngine`: classify the current message and extract current-message entities; it should not independently decide that old entity values remain valid.
- `ConversationContextManager`: resolve task continuity/switching, merge or clear values, track lifecycle/provenance, and identify missing slots.
- `ConversationCoordinator`: orchestrate NLU, context resolution, domain-service calls, and response selection.
- Domain services: remain responsible for authoritative healthcare data and business rules (for example, doctor availability and pharmacy hours).
- Response formatting: present resolved service data naturally in the user's language; it must not invent or modify domain results.

Avoid coupling generic context storage to a single domain model or hard-coding doctor-specific rules into the generic manager. Domain-specific task handlers may define their own slot schemas and validation.

## Task switching and context lifecycle

The implementation must define explicit policies for:

- How a new intent is distinguished from an elliptical follow-up.
- How confidence and conflicting entities affect the decision.
- Whether previous task contexts are suspended and resumable or simply replaced.
- When context expires (time-based and/or turn-based) and how stale values are prevented from being reused.
- How explicit reset/cancel language behaves.
- How a user can return to an earlier task without accidentally restoring stale dates or other expired values.

A new, clearly identified task must not inherit unrelated slots from the previous task. For example, a doctor specialty must never become a pharmacy attribute.

## Required tests

Add deterministic unit and coordinator tests for at least:

- Follow-up changes date while retaining specialty (`Kalau Jumat?`).
- Follow-up changes specialty while retaining date (`Kalau dokter umum?`).
- Follow-up changes only facility or time range while retaining other valid slots.
- A pharmacy-hours question switches away from doctor availability.
- Pharmacy follow-ups retain pharmacy task context without doctor slots.
- Switching back to doctor availability starts or resumes context according to the chosen lifecycle policy.
- Explicit reset/cancel clears the active task.
- Missing specialty/date prompts for only the missing value.
- Explicitly cleared values are not restored by a merge.
- Ambiguous or low-confidence messages do not silently corrupt context.
- Context expiration prevents stale entity reuse.
- Existing doctor availability, `kapan adanya?` / next-available behavior, idempotency, and reply-association tests continue to pass.

Use fixed dates and controlled clocks in tests. Assert intent, resolved task, merged slots, domain-service arguments, and response semantics—not merely that a non-empty response was returned.

## Implementation constraints and non-goals

- This phase is not permission to change the currently working doctor-availability behavior before the current state is committed.
- Preserve the current NLU-first approach; do not add an LLM call to every message just to merge context.
- Keep AI optional for ambiguous/open-ended language understanding, with all AI-proposed state validated by deterministic backend logic.
- Do not move intent detection, entity extraction, slot filling, or healthcare lookups into Flutter.
- Do not combine this phase with unrelated booking, UI, synchronization, or PostgreSQL concurrency work.
- Keep the implementation incremental and add regression tests before changing existing coordinator behavior.

## Implemented in the first slice

- Added `apps/chat/coordination/context_manager.py` with generic task resolution, entity merging, update provenance, explicit reset detection, follow-up detection, and a 30-minute context TTL.
- Reused the existing `Conversation.pending_action` JSON field; no healthcare model changes or database migrations were made.
- Added deterministic `FIND_PHARMACY_HOURS` rule detection for common Indonesian and English opening-hours questions.
- Added doctor-to-pharmacy switching and pharmacy follow-up retention. Pharmacy responses explicitly state that opening-hour data is not configured; no hours or pharmacy records are fabricated.
- Routed doctor request entity updates through the context manager and retained the existing doctor schedule service.
- Added unit and coordinator regression tests for context merge, task switching, reset, expiration, and pharmacy follow-ups.

The current slice is intentionally limited. Pharmacy location/services, full task schemas, richer ambiguity handling, and complete lifecycle/resumption policies remain future work. The current TTL is 30 minutes. Legacy pending-action records without timestamps remain compatible and are not expired until a later successful context resolution timestamps them. The current TTL is 30 minutes. Legacy pending-action records without timestamps remain compatible and are not expired until a later successful context resolution timestamps them. The current TTL is 30 minutes. Legacy pending-action records without timestamps remain compatible and are not expired until a later successful context resolution timestamps them.

## Remaining completion criteria

The initial component is implemented, but the broader context-management phase is not complete. Remaining work includes richer task schemas, explicit-clearing semantics, ambiguity/confidence handling, a documented suspend/resume policy, broader task-family coverage, and tests for every supported lifecycle transition. Existing doctor-availability, next-available, and pharmacy-hours flows must remain regression-tested. This component is not the general Action/Workflow engine described by the platform specifications.


## Verified initial implementation (16 December 2026)

The following manual conversation was exercised successfully against the development data:

1. `Besok ada dokter jantung?` returned the Cardiology schedule for the requested date.
2. `Kalau Jumat?` retained Cardiology and changed only the date.
3. `Apotek buka jam berapa?` switched the active task to pharmacy hours and listed multiple configured pharmacies.
4. `Kalau hari Minggu?` retained the pharmacy task and returned each pharmacy's Sunday hours, including closed status.
5. `Besok ada dokter umum?` switched back to doctor availability and returned General Practice results.

The developer also reported 9 passing tests in `apps.chat.tests.test_pharmacy_context_switching` and 2 passing tests in `apps.healthcare.test_pharmacy_services`. These focused results do not imply that the entire Django or Flutter suite was rerun.

The pharmacy directory currently uses fictional demo records stored in the `pharmacy_directory` AppSetting. It does not yet provide pharmacy entity selection, live/open-now semantics, public-holiday overrides, overnight intervals crossing midnight, or a normalized pharmacy model. See [Pharmacy Data Setup](backends/django_chat/PHARMACY_DATA_SETUP.md).


## Doctor availability calendar-range update (17 December 2026)

The doctor-availability coordinator now accepts full calendar-month ranges as well as calendar-week ranges. `bulan depan` / `next month` resolve to the next calendar month's first and last dates; `bulan ini` / `this month` resolve to the current calendar month. The coordinator searches each date in the range and an explicit new range takes precedence over a previously stored date range. The 17 December 2026 focused schedule/NLU regression run passed 46 tests.

Facility discovery is not part of this context-manager implementation. General facility listing and specialty-filtered facility listing must be separate requests; neither should inherit a prior doctor schedule or return appointment intervals.
