# Healthcare Domain — Django Implementation

**Status:** Implemented domain foundation and doctor-availability query; booking API is incomplete.  
**Last updated:** 1 December 2026

## 1. Scope

The `apps.healthcare` Django app provides a first healthcare domain demonstration. It models healthcare facilities, departments, doctors, facility-specific doctor assignments, standardized medical specialties, recurring schedules, and appointments.

The current implementation supports querying doctors with available schedule intervals for a requested date and specialty. It does not yet provide a complete patient booking workflow or production-ready appointment concurrency guarantees.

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

A `DoctorSchedule` defines a recurring session by weekday and time range, constrained by effective dates and the assignment's active state. The availability service receives a requested date, specialty, and optional facility ID.

At a high level, it:

1. Finds active assignments matching the requested specialty and optional facility.
2. Checks that the assignment and schedule are effective on the requested date.
3. Matches the weekday and schedule session.
4. Accounts for confirmed appointments when deriving available intervals.
5. Returns doctor, facility, specialty, and available interval information for the responder.

The service is the source of truth for schedule availability. Gemma may extract the user's requested specialty/date and phrase the result, but it must not invent doctors, facilities, or times.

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

The current `GemmaResponder` has a keyword-based availability-question gate. For recognized requests it asks Gemma to extract a JSON intent containing:

```json
{
  "intent": "find_available_doctors",
  "specialty": "General Practitioner",
  "date": "YYYY-MM-DD",
  "facility_id": null
}
```

The extraction prompt receives Django's dynamic date/time/calendar context. Django validates the extracted date, rejects past dates, calls `get_available_doctors()`, and sends the verified data to Gemma for a concise natural-language response.

Known limitations:

- The keyword gate can miss paraphrased availability questions that do not contain one of its configured keywords.
- Intent/date extraction depends on model output and must be validated.
- The general calendar context includes correct current/next-week ranges, but mobile testing has shown Gemma can still answer a calendar question incorrectly. Exact calendar answers should be handled deterministically in Django.
- Live model behavior should be tested separately from unit tests that mock inference.

## 7. API status

The current backend exposes authentication and chat APIs. The healthcare models, admin, seed command, and availability service exist, but the following public endpoints are not yet documented as implemented:

- Facility listing/detail.
- Doctor/specialty listing/detail.
- Date-based availability REST endpoint.
- Appointment create/list/detail/cancel endpoints.

These are candidate next steps, not claims about the current API surface.

## 8. Verification recorded on 1 December 2026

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

The separate `apps/chat/tests/test_ai_responses.py` evaluation runner can exercise doctor-availability questions through the configured AI responder and Healthcare availability service. Unlike the isolated Django healthcare tests above, this runner is intended to query the configured application database containing the data injected by `seed_healthcare`. It uses Python's `unittest.TestCase` rather than Django's `SimpleTestCase`/`TestCase` database behavior. Ensure the active Django settings point to the intended development database and that its Healthcare seed data is present before evaluating availability responses. The runner's selected-test progress counter reports position within the selected subset; original case numbers remain unchanged.

## 9. Related documentation

- [Django Backend Guide](README.md)
- [Backend Architecture](../ARCHITECTURE.md)
- [Project Overview](../../PROJECT_OVERVIEW.md)
- [Development Roadmap](../../DEVELOPMENT_ROADMAP.md)
