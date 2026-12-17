# Pharmacy directory (MVP)

**Last reviewed:** 17 December 2026

The initial pharmacy directory is stored in the existing `AppSetting` JSON field. This avoids a schema migration while supporting multiple pharmacies with different weekly opening hours.

## Seed development data

From `backends/django_chat` with the project's virtual environment active:

```bash
python manage.py seed_pharmacies
```

The command creates or updates the `pharmacy_directory` setting with three **fictional demo pharmacies**. Names, addresses, phone numbers, and opening hours are sample data only. They must be replaced with verified information before any production use. Running the command again resets this setting to the bundled demo fixture.

## Verify

```bash
python manage.py test apps.chat.tests.test_pharmacy_context_switching
python manage.py test apps.healthcare.test_pharmacy_services
```

The assistant lists configured active pharmacies and their hours for the requested day. A follow-up such as `Kalau hari Minggu?` updates the day while retaining the pharmacy task. A new doctor-availability request switches back to the doctor task. `ConversationContextManager` now owns this supported cross-turn task continuation and switching behavior; the same manager also supports the current doctor-availability context. See [Conversation Context Manager](../../CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md). If the setting is missing or inactive, the assistant says that the data is unavailable instead of inventing hours. The directory is a lightweight configuration-backed MVP, not a normalized pharmacy database or a verified real-world directory.

## Data format

`weekly_hours` uses weekday keys `0` through `6` (Monday through Sunday). An open day has `opens_at` and `closes_at` in `HH:MM` format. A closed day uses `{"is_closed": true}`.

For real data, edit the `pharmacy_directory` AppSetting in Django Admin or replace the seed fixture with verified records. This MVP does not model public holidays or overnight intervals that cross midnight.
