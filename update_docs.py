from pathlib import Path
root=Path('/mnt/data/medchat_docs_update')

def replace_once(path, old, new):
    p=root/path; s=p.read_text();
    if old not in s: print('MISSING',path,old[:80]); return
    p.write_text(s.replace(old,new,1))

def append(path, heading, body):
    p=root/path; s=p.read_text()
    if heading in s: return
    p.write_text(s.rstrip()+"\n\n"+heading+"\n\n"+body.strip()+"\n")

# Root README: add current appointment conversation support and outstanding defects.
replace_once(Path('README.md'),
"- The conversation model stores pending-action context for doctor-availability and pharmacy-hours continuation, including task switching, reset detection, timestamps, and expiration.\n",
"- The conversation model stores pending-action context for doctor-availability and pharmacy-hours continuation, including task switching, reset detection, timestamps, and expiration.\n- Appointment interactions are integrated into the chat through compact booking/cancellation action markers, booking and cancellation event cards, and the existing appointment GENUI dialog. The standalone calendar/booking entry point and Ongoing appointment views remain available.\n")
append(Path('README.md'), '## Current issues to carry forward — 17 December 2026', '''
- **Flutter Web text rendering:** Chrome displays the conversation again, but some glyphs appear as empty squares and digits/spacing in schedule text look abnormal. The raw Django Markdown supplied during manual testing contains the expected characters, so investigate Flutter-side Markdown/text styling, font fallback, letter spacing, Unicode dash/list rendering, and custom appointment-card/timestamp text. Root cause is not yet confirmed.
- **Informal Indonesian cancellation phrasing:** `saya mau batalkan` is recognized and displays active appointment choices, but `saya mau batalin booking` currently falls through to an unrelated doctor-selection response. Extend cancellation recognition for informal Indonesian and mixed-language variants, ensure cancellation routing takes priority, and add regression tests.

These are known follow-up defects, not completed fixes. Preserve the working Android booking flow and Chrome startup/rendering while investigating them.
''')

# Project overview update current workflow paragraph.
replace_once(Path('docs/PROJECT_OVERVIEW.md'),
"The first appointment-booking slice is now implemented on this development branch: authenticated specialty, doctor, availability, appointment create/list, and cancellation APIs; 30-minute configurable slots; transactional assignment locking and account-scoped idempotency; a Flutter GENUI component catalog; local Drift persistence; and Ongoing Active/History integration. It remains an initial workflow rather than a complete production booking product: generic workflow instances, chat natural-language initiation, payments, and PostgreSQL concurrency verification remain outstanding.",
"The first appointment-booking slice is implemented: authenticated specialty, doctor, availability, appointment create/list, and cancellation APIs; 30-minute configurable slots; transactional assignment locking and account-scoped idempotency; a Flutter GENUI component catalog; local Drift persistence; and Ongoing Active/History integration. Conversational chat integration is also implemented for the appointment paths currently supported: a booking-intent response displays one compact Booking action that opens the existing booking dialog; successful booking/cancellation operations are appended as appointment event cards; and cancellation intent can request active appointment choices. The standalone toolbar booking entry point remains available. This is still a feature-scoped implementation, not a general workflow engine or arbitrary server-driven GENUI runtime. PostgreSQL concurrency verification, detail/reschedule flows, payments, and broader workflow state remain outstanding.")
append(Path('docs/PROJECT_OVERVIEW.md'), '## Current regression issues — 17 December 2026', '''
- **Flutter Web/Chrome text rendering:** the app now starts and displays chat in Chrome, but some characters render as empty square glyphs and digits/spacing in schedule text appear abnormal. The raw Django Markdown inspected during manual testing contains the expected characters. The defect is therefore currently localized to the Flutter rendering path as an investigation hypothesis; font fallback, letter spacing, Unicode punctuation, Markdown list rendering, and appointment-card/timestamp styles still need inspection. The exact cause is unconfirmed.
- **Cancellation NLU coverage:** `saya mau batalkan` is recognized and returns active appointment cancellation choices. The informal phrase `saya mau batalin booking` is not currently recognized and falls through to doctor selection. Add informal Indonesian and mixed-language examples, prioritize cancellation routing over doctor selection, and add coordinator regression tests.

Do not mark either issue resolved until the Chrome rendering and NLU regression tests pass and the flows are manually verified. Android booking behavior must remain intact.
''')

# Roadmap correct booking section and remove duplicated verification rows.
replace_once(Path('docs/DEVELOPMENT_ROADMAP.md'),
"- Local Drift appointment persistence and Ongoing Active/History integration, including derived expiry.\n\nRemaining booking work:",
"- Local Drift appointment persistence and Ongoing Active/History integration, including derived expiry.\n- Conversational booking initiation: a recognized booking request produces a single compact Booking action that opens the existing booking dialog; it does not add a separate Status action or embed a full calendar in the chat bubble.\n- Booking and cancellation event cards are appended to chat history; earlier event cards remain unchanged. Cancellation intent can return active appointment choices with per-appointment cancellation actions.\n- The standalone calendar/toolbar booking entry point remains supported.\n\nRemaining booking work:")
replace_once(Path('docs/DEVELOPMENT_ROADMAP.md'),
"- Add chat natural-language initiation and resumable cross-session workflow state.\n", "- Expand conversational appointment intent coverage and add resumable cross-session workflow state.\n")
# remove exact repeated duplicate test rows
p=root/'docs/DEVELOPMENT_ROADMAP.md'; s=p.read_text(); line='| Focused doctor schedule/NLU regression suite (17 Dec 2026) | 46 tests passed across four named test modules |\n'; first=s.find(line)
if first>=0:
    prefix=s[:first+len(line)]; suffix=s[first+len(line):].replace(line,''); p.write_text(prefix+suffix)
append(Path('docs/DEVELOPMENT_ROADMAP.md'), '### 7. Conversational GENUI and current regressions — 17 December 2026', '''
Implemented in the current development slice:

- Booking intent displays a short conversational instruction and exactly one compact Booking button. Tapping it opens the same appointment dialog used by the toolbar calendar action.
- Booking completion is represented by a new appointment event card in the conversation. Chat history is append-only; a later cancellation event does not rewrite the original booking card.
- Cancellation intent can present active appointments as selectable cancellation options. The user can choose an appointment and proceed through the cancellation confirmation flow; a successful cancellation is represented by a separate event card.
- Status remains available through the Ongoing destination or a separate status request, rather than being shown as a second button beside the booking action.
- The standalone booking UI remains available.

Outstanding regressions:

1. **Chrome text rendering:** the app is visible again in Chrome, but some glyphs appear as empty squares and schedule digits/spacing look abnormal. Raw Django Markdown inspected during testing contains the correct characters. Investigate Flutter Markdown/text styles, font fallback, letter spacing, Unicode punctuation/list markers, and custom appointment card/timestamp rendering. Root cause is not confirmed.
2. **Informal Indonesian cancellation phrasing:** `saya mau batalkan` works, while `saya mau batalin booking` falls through to an unrelated doctor-selection response. Add informal Indonesian and mixed-language phrases and regression tests; cancellation must win over doctor-selection routing.

Preserve Chrome startup and the previously working Android booking flow while fixing both issues. These issues are not yet resolved and must not be reported as passing.
''')

# Healthcare guide currently contradicts implemented booking; replace top status/scope and add chat flow.
replace_once(Path('docs/backends/django_chat/HEALTHCARE.md'),
"**Status:** Implemented domain foundation and doctor-availability query; booking API is incomplete.  ",
"**Status:** Healthcare domain, appointment APIs, and the first Flutter booking/cancellation experience are implemented; production hardening remains.  ")
replace_once(Path('docs/backends/django_chat/HEALTHCARE.md'),
"The current implementation supports querying doctors with available schedule intervals for a requested date and specialty, including calendar-week and calendar-month searches orchestrated by the chat coordinator. It does not yet provide a complete patient booking workflow, general facility-list API, or production-ready appointment concurrency guarantees.",
"The implementation supports doctor availability queries and an initial appointment lifecycle: authenticated appointment creation/list/cancellation APIs, configurable 30-minute slots, booking validation, account-scoped idempotency, and Flutter booking UI with local Drift persistence and Ongoing Active/History integration. A feature-scoped conversational integration can open the booking dialog, show active appointment cancellation choices, and append booking/cancellation event cards to chat history. It is not a general workflow engine or a production-ready healthcare booking product; PostgreSQL concurrency validation and broader scheduling policies remain outstanding. A general facility-list API is also not implemented.")
append(Path('docs/backends/django_chat/HEALTHCARE.md'), '## Conversational appointment interaction — 17 December 2026', '''
The chat coordinator and message API use application-specific markers to connect conversational intent to the appointment UI. The current supported presentation flow is:

- A recognized booking request returns a short instruction plus `[[MEDCHAT_BOOKING_BUTTON]]`. Flutter renders one compact Booking action and opens the same booking dialog as the toolbar calendar icon.
- A successful booking is represented by an appointment event marker/card containing the appointment details. The card is appended to the conversation; it is not later edited in place.
- A recognized cancellation request returns `[[MEDCHAT_CANCEL_APPOINTMENTS]]`; the message API resolves active appointments and supplies cancellation choices. The client presents per-appointment actions and confirmation. A successful cancellation creates a separate cancellation event card.
- Ongoing remains the separate place to review Active and History appointment records. A Status action is not included beside the Booking button.

The implementation is feature-scoped and uses the existing appointment records/API. It should not be described as a general-purpose server-driven workflow engine.

### Known cancellation-intent coverage gap

The phrase `saya mau batalkan` is covered by the current coordinator tests. Manual testing found that `saya mau batalin booking` is not recognized and instead reaches an unrelated doctor-selection response. Add informal Indonesian and mixed-language variants, ensure cancellation routing has priority over doctor-selection intent, and extend `test_coordinator_booking_prompt` coverage.
''')

# Coordinator docs add NLU gap and feature markers.
append(Path('docs/backends/django_chat/CONVERSATION_COORDINATION.md'), '## Conversational appointment routing — 17 December 2026', '''
The coordinator includes a feature-scoped appointment interaction path in addition to doctor-availability routing:

- Booking intent returns a compact Booking-button marker for Flutter to open the existing appointment dialog.
- Cancellation intent returns a cancellation-options marker. The message API resolves active appointment records and returns structured choices.
- Booking and cancellation outcomes are persisted as separate appointment event messages/cards; earlier conversation events are not rewritten.
- The standalone booking entry point and Ongoing appointment views remain supported.

A current language-coverage gap remains: `saya mau batalkan` is recognized, but `saya mau batalin booking` currently falls through to doctor selection. Informal Indonesian and mixed-language cancellation phrases need additional patterns and regression tests. Cancellation classification must take precedence over doctor-selection routing when both patterns could match.
''')

# Flutter guide replace outdated live GENUI claim and append rendering issue.
replace_once(Path('docs/med_chat/README.md'),
"This is still a basic text response exchange. The backend now has an NLU-first coordinator with AI fallback, but the canonical AI Response Contract, general action/workflow orchestration, and live server-driven GENUI rendering are not yet implemented.",
"The chat supports the basic text exchange plus a feature-scoped appointment GENUI integration. Booking intent can render one compact Booking action that opens the existing booking dialog; cancellation intent can render active appointment choices; and booking/cancellation outcomes appear as append-only appointment event cards. This does not constitute general live server-driven GENUI rendering, a canonical AI Response Contract, or general action/workflow orchestration.")
replace_once(Path('docs/med_chat/README.md'),
"- No complete dynamic server-driven GENUI workflow rendering in live chat.\n", "- No general dynamic server-driven GENUI workflow rendering beyond the feature-scoped appointment interactions.\n")
replace_once(Path('docs/med_chat/README.md'),
"- Registration/password reset and complete healthcare booking workflows are not complete. The backend now contains a healthcare domain and doctor-availability foundation; see the [Healthcare Domain Guide](../backends/django_chat/HEALTHCARE.md).",
"- Registration/password reset and production-complete healthcare workflows remain incomplete. The first appointment booking/cancellation workflow is implemented, with production scheduling and concurrency hardening still required; see the [Healthcare Domain Guide](../backends/django_chat/HEALTHCARE.md).")
append(Path('docs/med_chat/README.md'), '## Known Flutter Web rendering issue — 17 December 2026', '''
Chrome previously rendered the app successfully, then showed a blank screen during a later development run. The latest local test again displays the conversation, but some characters in schedule/appointment text appear as empty square glyphs and digits have unusual spacing. The raw Markdown retrieved from Django contains the expected date, time, and punctuation characters. The defect is currently under investigation in the Flutter rendering path; inspect Markdown text styles, font fallback, letter spacing, Unicode dash/list handling, and appointment-card/timestamp styles. The exact cause is not confirmed. Do not change correct backend Markdown solely to mask a client rendering defect. Verify both Chrome and Android after any fix.
''')

# UI guidance add concrete feature patterns + issue.
append(Path('docs/UI_GUIDELINES.md'), '## Appointment chat interaction — 17 December 2026', '''
The current appointment chat integration uses concise conversational transitions and compact, task-specific controls:

- Booking prompt: show one Booking action that opens the same appointment dialog as the toolbar calendar icon. Do not place a second Status action beside it or embed the full calendar in the chat bubble.
- Booking result: append an appointment information card to the conversation.
- Cancellation: show active appointment choices with per-appointment Cancel actions only when cancellation is requested. Confirm before executing cancellation.
- Cancellation result: append a separate cancellation event card. Preserve the original booking card and the chronological conversation history; do not mutate earlier event cards.
- Appointment status/history remains available through Ongoing or a separate status request.

These patterns are currently implemented for the appointment feature only; they do not imply a generic workflow renderer.

## Known text-rendering regression — 17 December 2026

Flutter Web/Chrome currently displays the chat but some schedule characters appear as missing-glyph squares and numeric text has unexpected spacing. The raw Django Markdown is correct in the reproduced case. Investigate client typography and Markdown rendering (font fallback, letter spacing, Unicode punctuation, list markers, and custom card/timestamp styles). Do not assume a backend data/Markdown defect without evidence. Confirm the fix on Chrome and Android.
''')

# Documentation index reflect conversational workflow and known issues in docs references.
replace_once(Path('docs/README.md'),
"- [Healthcare Domain Guide](backends/django_chat/HEALTHCARE.md) — implemented healthcare models, specialty normalization, schedules, availability service, pharmacy-hours MVP, seed data, and booking limitations.",
"- [Healthcare Domain Guide](backends/django_chat/HEALTHCARE.md) — healthcare models, schedules, availability, appointment APIs, conversational booking/cancellation integration, pharmacy-hours MVP, seed data, and remaining hardening.")

print('Updated documentation files:')
for f in ['README.md','docs/PROJECT_OVERVIEW.md','docs/DEVELOPMENT_ROADMAP.md','docs/backends/django_chat/HEALTHCARE.md','docs/backends/django_chat/CONVERSATION_COORDINATION.md','docs/med_chat/README.md','docs/UI_GUIDELINES.md','docs/README.md']:
 print(f)
