# MedChat Speech Feature — Cross-Platform Test Plan

## Scope

The implementation uses explicit push-to-talk speech recognition and on-demand assistant speech playback. Voice mode includes a live microphone-level waveform on Flutter Web and separate Discard/Submit actions.

- Speech-to-text: `speech_to_text`.
- Text-to-speech: `flutter_tts`.
- Languages exposed in the input: Indonesian (`id_ID`) and English (`en_US`).
- Recognized text appears in a read-only, approximately six-line voice transcript panel. It is not sent automatically; the user chooses Discard or Submit.
- Assistant speech is started only when the user presses the speaker control and can be stopped from that control.

## Shared scenarios — run on Chrome and a physical Android device

| ID | Scenario | Expected result |
|---|---|---|
| STT-01 | Grant microphone permission and tap Tap to speak | Voice mode starts, the text draft is cleared, and the listening panel appears |
| STT-02 | Speak a short Indonesian request | Indonesian transcript appears in the read-only voice panel |
| STT-03 | Speak a short English request | English transcript appears in the read-only voice panel |
| STT-04 | Press Discard | Recognition stops, transcript is discarded, and text composer is empty |
| STT-05 | Press Submit | Latest recognized transcript is sent once; composer is empty after returning to text mode |
| STT-06 | Enter voice mode with an existing unsent text draft | Existing draft is cleared before recording starts |
| STT-07 | Deliver a delayed recognition callback after Discard or Submit | Callback does not repopulate the empty text composer |
| TTS-01 | Press speaker on an Indonesian assistant response | Indonesian voice reads the response |
| TTS-02 | Press speaker on an English assistant response | English voice reads the response |
| TTS-03 | Press Stop while speaking | Playback stops |
| TTS-04 | Press speaker on a second response while the first is speaking | First playback stops and second response begins |
| TTS-05 | Assistant response contains Markdown | Spoken output omits common Markdown markers and link URLs |
| UX-01 | Use keyboard input while speech is unavailable | Existing text chat continues working |
| UX-02 | Navigate away while recording | Recording is stopped |
| UX-03 | Speak a transcript longer than six lines | Voice panel remains six lines tall and does not add an internal scrollbar |
| UX-04 | Enter and leave voice mode repeatedly | Composer height transition is smooth; text and voice drafts do not carry over |
| UX-05 | Observe waveform while speaking and pausing | Waveform responds to microphone level and settles during pauses |

## Chrome-specific checks

- Use a current Chrome browser.
- Run on `localhost` or an HTTPS origin; grant microphone permission.
- Verify speech recognition with both `id_ID` and `en_US` where the browser speech service offers them.
- Verify browser speech synthesis has an installed Indonesian and English voice.
- Repeat with network disabled: speech recognition may stop working because the browser recognition service can depend on remote services. Do not treat offline STT as guaranteed.

## Android-specific checks

- Test on a physical device, not only an emulator.
- Grant microphone permission when requested.
- Verify a speech recognition service is installed and configured on the device.
- Verify Indonesian and English recognition locales are available.
- Verify Android TextToSpeech has Indonesian and English voices installed; download a voice in Android settings if needed.
- Test with network disabled. Device recognition and installed TTS voices may work offline, but availability depends on the OS engine and downloaded language data.

## Platform setup required in the host application

The provided source archive contains the Flutter `lib/`, `assets/`, and `pubspec.yaml` sources but does not contain `android/` or `ios/` host-project directories. Apply the following settings to the actual host project before building a native app.

### AndroidManifest.xml

Add these permissions inside the manifest root, before the `<application>` element:

```xml
<uses-permission android:name="android.permission.RECORD_AUDIO" />
<uses-permission android:name="android.permission.INTERNET" />
```

For Android 11+ package visibility, add this inside the `<manifest>` root:

```xml
<queries>
    <intent>
        <action android:name="android.speech.RecognitionService" />
    </intent>
    <intent>
        <action android:name="android.intent.action.TTS_SERVICE" />
    </intent>
</queries>
```

Ensure Android `minSdk` is at least 21 for `flutter_tts`.

### iOS Info.plist

Add user-facing descriptions for microphone and speech recognition:

```xml
<key>NSMicrophoneUsageDescription</key>
<string>MedChat uses the microphone so you can speak your messages.</string>
<key>NSSpeechRecognitionUsageDescription</key>
<string>MedChat uses speech recognition to convert your speech into editable text.</string>
```

## Limitations

- Speech recognition is intended for short, push-to-talk phrases, not continuous always-on transcription.
- Browser/device speech services and available locales differ by platform.
- Speech recognition is not guaranteed to work offline.
- The app must not automatically submit a transcript. Users explicitly choose Discard or Submit after reviewing the recognized text, especially for healthcare details and appointment requests. Submit captures the latest available recognition result; test this on each supported browser/device.
