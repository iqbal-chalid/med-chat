# Healthcare Domain — Django Implementation

**Status:** Healthcare domain, appointment APIs, and the first Flutter booking/cancellation experience are implemented; production hardening remains.  
**Last updated:** 17 December 2026

## 1. Scope

The `apps.healthcare` Django app provides a first healthcare domain demonstration. It models healthcare facilities, departments, doctors, facility-specific doctor assignments, standardized medical specialties, recurring schedules, and appointments.

The implementation supports doctor availability queries and an initial appointment lifecycle: authenticated appointment creation/list/cancellation APIs, configurable 30-minute slots, booking validation, account-scoped idempotency, and Flutter booking UI with local Drift persistence and Ongoing Active/History integration. A feature-scoped conversational integration can open the booking dialog, show active appointment cancellation choices, and append booking/cancellation event cards to chat history. It is not a general workflow engine or a production-ready healthcare booking product; PostgreSQL concurrency validation and broader scheduling policies remain outstanding. A general facility-list API is also not implemented.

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

At the uploaded 17 December 2026 development baseline, the healthcare models, admin, seed command, and availability service existed, but public booking endpoints were not implemented. The first GENUI booking implementation described in section 11 now adds authenticated specialty listing, date-based doctor listing, date-based availability, appointment create/list, and appointment cancellation endpoints.

Facility listing/detail and the separate facility-discovery behaviors described below remain future work. An appointment detail endpoint is also not part of this first booking slice.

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

## 11. Appointment booking API — first GENUI workflow

The first booking implementation adds authenticated endpoints under `/api/healthcare/`:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `booking-ui/` | Versioned, allowlisted GENUI component descriptions for the booking interaction |
| GET | `specialties/` | Active specialties with active doctor assignments |
| GET | `doctors/?specialty_id=<id>&date=YYYY-MM-DD` | Doctors with at least one bookable slot on the requested date |
| GET | `availability/?assignment_id=<id>&date=YYYY-MM-DD` | Fixed-duration bookable starts for one doctor assignment |
| GET | `appointments/` | Appointments owned by the authenticated account |
| POST | `appointments/` | Create a confirmed appointment |
| POST | `appointments/<uuid>/cancel/` | Cancel an appointment owned by the authenticated account |

All endpoints use the existing `AccountJWTAuthentication` configuration. The account is taken from the access token; clients cannot select another account in the request body.

### Slot policy

The initial appointment duration is 30 minutes and can be configured with `HEALTHCARE_APPOINTMENT_DURATION_MINUTES`. The service expands each active `DoctorSchedule` into fixed-duration slots. It excludes slots that cross the schedule boundary, overlap a confirmed appointment, or have already passed in the facility's timezone.

### Booking integrity

The create operation locks the doctor record and selected assignment inside a database transaction, then rechecks the requested slot before creating the appointment. Availability checks include confirmed appointments across all assignments for the same doctor, preventing simultaneous bookings at different facilities. The `booking_key` is a client-generated UUID, unique per account, and makes retries idempotent. The appointment end time and fee are determined by Django; the client cannot submit either value.

The doctor row lock serializes competing bookings for the same doctor across assignments on PostgreSQL. The SQLite development/test database does not provide equivalent row-lock concurrency guarantees; concurrency behavior must be verified after moving to PostgreSQL. The existing exact-start uniqueness constraint remains a final database guard, while the service enforces interval overlap.

### Mobile persistence and Ongoing

Flutter stores confirmed server appointments in its local Drift SQLite database. Local records are account-scoped and refreshed from Django when Ongoing is opened or refreshed manually. The booking page requires a successful server response before saving a local confirmed record; an offline attempt is not represented as a confirmed booking.

Ongoing's Active tab includes confirmed appointments until their scheduled end time. Confirmed appointments whose end time has passed move to History as `Expired`; this is a derived display state and does not rewrite the server's `CONFIRMED` status. Explicit `COMPLETED`, `CANCELLED`, and `NO_SHOW` statuses are retained from Django. Records are not deleted when they expire.

### GENUI boundary

Django exposes `GET /api/healthcare/booking-ui/` with a versioned declarative component description. Flutter validates it through `GenUiProcessor` and an allowlisted component catalog for specialty selection, doctor selection, date selection, time-slot selection, booking summary, and confirmation. Component events are routed through a typed action handler; backend data is rendered by registered Flutter widgets only. This is the first domain workflow, not yet the reusable cross-domain Action Registry or Workflow Engine described in the platform specifications. Booking is currently launched from shortcuts in Chat and Ongoing; natural-language chat-to-workflow initiation and general cross-session workflow instances remain future work.

## Conversational appointment interaction — 17 December 2026

The chat coordinator and message API use application-specific markers to connect conversational intent to the appointment UI. The current supported presentation flow is:

- A recognized booking request returns a short instruction plus `[[MEDCHAT_BOOKING_BUTTON]]`. Flutter renders one compact Booking action and opens the same booking dialog as the toolbar calendar icon.
- A successful booking is represented by an appointment event marker/card containing the appointment details. The card is appended to the conversation; it is not later edited in place.
- A recognized cancellation request returns `[[MEDCHAT_CANCEL_APPOINTMENTS]]`; the message API resolves active appointments and supplies cancellation choices. The client presents per-appointment actions and confirmation. A successful cancellation creates a separate cancellation event card.
- Ongoing remains the separate place to review Active and History appointment records. A Status action is not included beside the Booking button.

The implementation is feature-scoped and uses the existing appointment records/API. It should not be described as a general-purpose server-driven workflow engine.

After the booking API returns a successfully created appointment and the client has saved it locally, Flutter displays a non-dismissible success dialog. The dialog intentionally shows only the doctor's name, appointment date, and time, with one **OK** action. Tapping **OK** closes the dialog and returns the created appointment to the caller, which then appends the appointment event card to chat when booking was launched from Chat. The confirmation dialog is not shown for failed or unconfirmed requests; the full appointment details remain available in the chat card and Ongoing.

### Known cancellation-intent coverage gap

The phrase `saya mau batalkan` is covered by the current coordinator tests. Manual testing found that `saya mau batalin booking` is not recognized and instead reaches an unrelated doctor-selection response. Add informal Indonesian and mixed-language variants, ensure cancellation routing has priority over doctor-selection intent, and extend `test_coordinator_booking_prompt` coverage.
