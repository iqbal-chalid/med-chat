# MedChat Development Update — 18 December 2026

## Baseline

This update is based on `med-chat(20261218-064015).zip`.

## Implemented in this update

### Local typography

- Added bundled Noto Sans Regular, Medium, and Bold font assets.
- Configured the global Flutter Material theme to use Noto Sans.
- Included the Noto font license notice in `med_chat/assets/fonts/OFL.txt`.

### Account profile

- Added `Account.full_name` and migration `0002_account_full_name`.
- Initialize the MedChat account name from the linked Django user's full name, falling back to username/email.
- Added authenticated `GET /api/auth/profile/` and `PATCH /api/auth/profile/` endpoints.
- Login response now includes account ID, full name, email, username, and creation timestamp.
- Flutter `AppUser` now carries full name and email.
- Flutter session storage persists profile fields.
- Profile page displays full name, email, username, and account ID, and allows editing the full name.
- ConversationCoordinator can personalize greeting responses using the account full name.
- Session restoration attempts to refresh profile details when online and falls back to cached profile details when offline.

## Validation

- Python source compilation passed with `python -m compileall`.
- Django runtime tests could not be executed in the inspection environment because Django is not installed.
- Flutter formatting, analysis, and tests could not be executed because Flutter/Dart SDKs are not installed in the inspection environment.

## Not yet implemented

- Storage usage and cleanup UI.
- Doctor photo propagation through availability/booking APIs and Flutter doctor listings, including image error fallback.

These remain separate implementation tasks for the next development phases.

### Doctor profile photos

- Reused the existing `Doctor.photo_url` field; no database migration is needed.
- Exposed `doctor_photo_url` from doctor availability and booking assignment responses.
- Added doctor photo URL visibility to Django Admin's doctor list/search.
- Updated the GENUI doctor picker and reusable DoctorCard to show profile images when available and a person icon when missing or when image loading fails.

### Speech input and output

- Added `speech_to_text` and `flutter_tts`, with Indonesian (`id_ID`) and English (`en_US`) recognition options.
- Added on-demand assistant response playback; assistant responses are not spoken automatically.
- Added a dedicated voice-mode composer with a six-line read-only transcript, live microphone-level waveform on Flutter Web, and explicit Discard/Submit actions.
- Kept text and voice drafts separate: entering voice mode clears the text draft, and both Discard and Submit return to an empty text composer. Late recognition callbacks are ignored after voice mode ends.
- Voice-language preference follows the app language until explicitly selected, then persists independently.
- Added browser microphone lifecycle handling and cross-platform manual test guidance in `docs/speech/`.

### Profile storage usage

- Added an account-scoped estimate for locally stored chat text, conversation titles, and appointment details.
- Added a separate SQLite database-size measurement where the database backend exposes SQLite page metadata.
- Added a Storage section to Profile. The database total is explicitly labelled as shared device/app storage, not account-only usage.
- Existing Clear All Chat History remains the supported destructive cleanup action; pending synchronization tombstones are preserved by the existing repository workflow.

## Additional implementation limitations

- Speech recognition availability and offline behavior depend on the browser/device speech engine and installed locales. The same manual test scenarios for Chrome and physical Android are documented in `docs/speech/CROSS_PLATFORM_TEST_PLAN.md`.
- The archive does not include Android or iOS host-project directories. Native microphone permission entries must be added to the host project's manifest/Info.plist using the instructions in the speech test plan.
- The account storage figure is a logical estimate, not an exact per-user SQLite file allocation. The physical SQLite file is shared and includes indexes, metadata, and storage overhead.

## Voice input

- Provides Indonesian and English speech recognition with a separately persisted voice-language preference.
- Uses a dedicated voice mode with a six-line read-only transcript and a live microphone-level waveform on Flutter Web.
- Separates text and voice drafts: entering voice mode clears the text composer; Discard cancels and clears the transcript; Submit sends the latest recognized transcript. Both exit paths return to an empty text composer.
- Ignores delayed recognition callbacks after voice mode ends, preventing stale transcript text from reappearing.
- Animates the composer size between text and voice modes. Assistant responses are not spoken automatically; existing on-demand read-aloud remains available.

## Voice input verification

Manual verification should cover Android Chrome microphone permission, waveform responsiveness, long transcripts, both exit actions, stale callback handling, and smooth mode transitions. Flutter analysis, tests, and release build were not run in the implementation environment because the Flutter/Dart SDK was unavailable. See [Voice Input Implementation](speech/VOICE_INPUT_IMPLEMENTATION_20261218.md) and [Speech Cross-Platform Test Plan](speech/CROSS_PLATFORM_TEST_PLAN.md).
