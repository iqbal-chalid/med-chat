# Healthcare Domain — Django Implementation

**Status:** Implemented domain foundation and doctor-availability query; booking API is incomplete.  
**Last updated:** 17 December 2026

## 1. Scope

The `apps.healthcare` Django app provides a first healthcare domain demonstration. It models healthcare facilities, departments, doctors, facility-specific doctor assignments, standardized medical specialties, recurring schedules, and appointments.

The current implementation supports querying doctors with available schedule intervals for a requested date and specialty, including calendar-week and calendar-month searches orchestrated by the chat coordinator. It does not yet provide a complete patient booking workflow, general facility-list API, or production-ready appointment concurrency guarantees.

## 2. Domain model

| Model | Responsibility |
|---|---|
| `HealthcareFacility` | Healthcare organization/site, facility type, contact/location information, timezone, active state, and optional parent facility for branches. |
| `Department` | Department within a healthcare facility. |
| `Doctor` | Doctor's identity/profile, independent of a particular facility assignment. |
| `MedicalSpecialty` | Normalized medical specialty with name, code, description, and active state. |
| `DoctorAssignment` | Associates a doctor with a facility and optional department, specialty, position, consultation fee, effective dates, and active state. |
| `DoctorSchedule` | Recurring weekday session attached to a doctor assignment, with start/end times and effective dates. |
| `Appointment` | Appointment record associated with an application Account and doctor assignment, including date/time, fee snapshot, status, and patient notes. |

### Specialty relationship

Specialty belongs to `DoctorAssignment`, not directly to the global `Doctor` profile. A doctor can work at multiple facilities and have different specialties or positions at different assignments.

`DoctorAssignment.specialty` is a foreign key to `MedicalSpecialty`. This replaces the earlier free-text specialty field. Existing specialty text was migrated into normalized `MedicalSpecialty` records before the old field was removed. The availability service searches specialty name/code and relevant assignment/department text, and returns the specialty name and code in its result data.

## 3. Schedule and availability behavior

A `DoctorSchedule` defines a recurring session by weekday and time range, constrained by effective dates and the assignment's active state. The availability service receives a requested date, specialty, and optional facility ID. Calendar-week and calendar-month expansion is performed by `ConversationCoordinator`, which invokes the availability service once per date in the selected period. Calendar-week and calendar-month expansion is performed by `ConversationCoordinator`, which invokes the availability service once per date in the selected period. Calendar-week and calendar-month expansion is performed by `ConversationCoordinator`, which invokes the availability service once per date in the selected period.

At a high level, it:

1. Finds active assignments matching the requested specialty and optional facility.
2. Checks that the assignment and schedule are effective on the requested date.
3. Matches the weekday and schedule session.
4. Accounts for confirmed appointments when deriving available intervals.
5. Returns doctor, facility, specialty, and available interval information for the responder.

The service is the source of truth for schedule availability. The current NLU entity extractor may extract the requested specialty/date/facility and the coordinator may call the service directly. Requests that do not match the configured rules can still fall back to AI. Neither NLU nor AI may invent doctors, facilities, or times.

### Important limitations

- A schedule interval is not automatically a set of fixed-duration bookable slots.
- The appointment duration/slot policy has not been finalized.
- A conditional uniqueness constraint on an exact appointment start time does not by itself prevent arbitrary overlapping appointments.
- The booking service must validate overlap and effective schedule rules and must handle concurrent requests safely before the system can be considered booking-ready.
- Django model `save()` does not automatically call `full_clean()`; API/service code must invoke validation deliberately.

## 4. Appointment status and lifecycle

The Appointment model includes statuses:

- `CONFIRMED`
- `CANCELLED`
- `COMPLETED`
- `NO_SHOW`

The current default is automatic confirmation when an appointment record is created. Payment integration is not part of the current scope. Appointment model/admin support does not mean the complete booking API or user-facing booking flow exists.

## 5. Demonstration data

The `seed_healthcare` management command creates or updates:

- 3 fictional healthcare facilities.
- 11 departments.
- 10 doctors and their facility assignments.
- Normalized MedicalSpecialty records.
- Recurring doctor schedules for **1 November–31 December 2026**.

Run from `backends/django_chat/`:

```bash
python manage.py seed_healthcare
```

The command is intended for demonstration/testing data, not real healthcare records. Re-running it creates or updates the seeded entities.

## 6. AI availability integration

The current request path is NLU-first. `ConversationCoordinator` calls `NLUEngine` on the latest user message. When the rules recognize a doctor-availability request, `EntityExtractor` extracts supported specialty/date/facility values and the coordinator calls `get_available_doctors()` directly. The coordinator asks for missing specialty/date information, rejects past dates, and formats the returned service data. No Gemma inference is required for a request handled entirely by this deterministic branch.

If a request does not match the current NLU rules, it falls through to the configured responder. Gemma's system prompt still defines the assistant's scope and fallback behavior, but the model is not the source of availability truth.

Known limitations from the 3 December 2026 evaluation:

- `Apakah hari ini ada dokter umum hari ini?` was routed to AI; the rule set does not yet recognize this `ada ... hari ini` phrasing as an availability request.
- `Dokter spesialis yang tersedia apa saja?` was routed through the doctor-availability NLU branch, but there is no dedicated list-available-specialties intent yet. A clarification response is not the same as returning the specialty catalogue.
- `Minta jadwal dokter kulit untuk minggu depan` was routed to NLU, but calendar-week and calendar-month parsing/querying are implemented; arbitrary explicit ranges remain future work; asking for a specific date is clarification, not a completed week-range search.
- Date/time phrasing coverage is incomplete. Some current-date questions still fall back to Gemma.
- Pattern-based rules can miss paraphrases, mixed-language phrases, and punctuation variants.
- The live AI evaluation runner must be checked for semantic correctness, not only non-empty response status. See [Conversation Coordination and NLU](CONVERSATION_COORDINATION.md).

Subsequent implementation update: Indonesian doctor-request phrasing now routes through the deterministic coordinator. Calendar-week requests (`minggu ini` / `minggu depan`) and calendar-month requests (`bulan ini` / `bulan depan`) query each date in the range and present the nearest available day plus other available dates. Month calculations handle year rollover and month length; a current-month query starts at today. When the date is not yet known, the coordinator identifies facilities offering the specialty and asks for a numbered choice if multiple facilities match. Patient-facing schedules show only appointment intervals and doctor names, with the facility displayed once in the heading. The seeded schedules currently stop at 31 December 2026, so future-month searches require additional schedule data. See [Conversation Coordination and NLU](CONVERSATION_COORDINATION.md) for the current behavior.

## 7. API status

The current backend exposes authentication and chat APIs. The healthcare models, admin, seed command, and availability service exist, but the following public endpoints are not yet documented as implemented:

- Facility listing/detail (including the conversational facility-discovery behavior described below).
- Doctor/specialty listing/detail.
- Date-based availability REST endpoint.
- Appointment create/list/detail/cancel endpoints.

These are candidate next steps, not claims about the current API surface.

## 8. Verification records

Commands and reported results:

```bash
python manage.py check
python manage.py seed_healthcare
python manage.py test apps.healthcare
python manage.py test
```

Recorded results:

- Django system check: no issues.
- Seed command: 3 facilities, 11 departments, and 10 doctors created/updated; schedules cover 1 November–31 December 2026.
- Healthcare tests: 10 passed.
- Complete Django test suite: 35 passed.

These results are point-in-time development verification. Rerun all commands against the exact checkout being submitted.

### Live AI availability evaluation

The separate `apps/chat/tests/test_ai_responses.py` evaluation runner exercises doctor-availability questions through `ConversationCoordinator`, which routes recognized patterns through NLU and falls back to the configured AI responder for unrecognized wording. Unlike the isolated Django healthcare tests above, this runner is intended to query the configured application database containing the data injected by `seed_healthcare`. It uses Python's `unittest.TestCase` rather than Django's `SimpleTestCase`/`TestCase` database behavior. Ensure the active Django settings point to the intended development database and that its Healthcare seed data is present before evaluating availability responses. The runner's selected-test progress counter reports position within the selected subset; original case numbers remain unchanged. It prints a green `NLU` or yellow `AI` source indicator per case and in its compact summary. The 3 December evaluation passed 11/11 cases with 5 NLU-routed and 6 AI-routed cases; this source label identifies the path, not semantic quality.

## 9. Related documentation

- [Django Backend Guide](README.md)
- [Backend Architecture](../ARCHITECTURE.md)
- [Project Overview](../../PROJECT_OVERVIEW.md)
- [Development Roadmap](../../DEVELOPMENT_ROADMAP.md)
- [Conversation Coordination and NLU](CONVERSATION_COORDINATION.md)


## 10. Facility discovery behavior — planned

The existing clinic-selection prompt is part of doctor-availability lookup; it is not a general facility directory. Two separate conversational behaviors are required and are not yet implemented:

- An unqualified question such as `klinik yang tersedia di mana saja?` should list all registered clinics and hospitals, independent of the previous doctor specialty or date context.
- A qualified question such as `klinik untuk jantung di mana saja?` should list every facility whose registered services/doctor assignments support cardiology. It should list facility names only, without doctor names, appointment dates, or schedule intervals.

These behaviors need a facility/service query and dedicated NLU routing. They must not be implemented by replaying the last doctor-availability response or by invoking the schedule formatter.
