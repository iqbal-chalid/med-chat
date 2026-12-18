# Voice Input Implementation — 18 December 2026

## User-facing behavior

- The normal chat composer remains the text-entry mode. Its lower control row contains a compact flag-only voice-language selector, Tap to speak, and the existing Send action.
- Voice mode clears any unsent text draft before recognition starts, keeping text and voice drafts separate.
- During voice mode, the transcript field is read-only and expanded to approximately six visible lines. It has no internal scrolling; the latest recognized text remains visible as recognition updates arrive.
- The listening status and live microphone waveform appear only in voice mode. The waveform reflects measured microphone amplitude rather than a decorative timer animation.
- Voice mode provides two explicit actions:
  - **Discard** cancels recognition, discards the transcript, stops the waveform monitor, and returns to an empty text composer.
  - **Submit** stops recognition, captures the latest recognized transcript, stops the waveform monitor, submits the transcript through the existing chat send callback, and returns to an empty text composer.
- Both exit paths clear the composer. Recognition callbacks arriving after voice mode has ended are ignored so stale partial/final results cannot repopulate the field.
- The voice panel expands/collapses with an animated size transition.
- The language selector is disabled while recording. The voice language initially follows the app language and is persisted independently after explicit selection. Indonesian (`id_ID`) and English (`en_US`) are supported options.
- No automatic speech playback of assistant responses is introduced. Existing on-demand read-aloud behavior remains separate.

## Live waveform implementation

On Flutter Web, `VoiceLevelMonitor` obtains a microphone stream through the browser MediaDevices API and samples time-domain audio through a Web Audio `AnalyserNode`. Waveform bar levels are derived from the sampled audio buffer and updated periodically. Audio is routed through a zero-gain node to avoid microphone feedback. Stopping or disposing the monitor cancels sampling, stops microphone tracks, and closes the `AudioContext`.

On non-web platforms, the monitor uses a no-op implementation; speech recognition continues to use the existing `speech_to_text` service.

## Browser requirements and validation

- Browser microphone access requires user permission and a secure context (normally HTTPS; localhost is an exception).
- Android Chrome must be tested on the target device. Recognition and the separate waveform-monitor stream may have browser/device-specific permission and lifecycle behavior.
- Browser or operating-system speech services may stop recognition independently; the UI offers explicit Discard and Submit actions but cannot guarantee indefinite continuous recognition.
- The implementation environment did not have the Flutter/Dart SDK, so `dart format`, `flutter analyze`, `flutter test`, and `flutter build web --release` were not run for this revision.
