import 'package:flutter/foundation.dart';
import 'package:speech_to_text/speech_recognition_result.dart';
import 'package:speech_to_text/speech_to_text.dart';

/// One app-wide speech recognizer. The plugin recommends one instance per app.
class SpeechToTextService extends ChangeNotifier {
  SpeechToTextService._();

  static final SpeechToTextService instance = SpeechToTextService._();

  final SpeechToText _speech = SpeechToText();
  bool _initialized = false;
  bool _available = false;
  bool _isListening = false;
  bool _isStarting = false;
  String _recognizedText = '';
  String? _errorMessage;
  double _soundLevel = 0;

  bool get isAvailable => _available;

  /// True while the browser is starting recognition or actively listening.
  ///
  /// On Flutter Web, the browser's `listening` status can arrive after
  /// `SpeechToText.listen()` completes, so the starting state must be kept
  /// separate from the plugin's immediate `isListening` value.
  bool get isListening => _isStarting || _isListening;
  String get recognizedText => _recognizedText;
  String? get errorMessage => _errorMessage;
  double get soundLevel => _soundLevel;

  Future<bool> initialize() async {
    if (_initialized) return _available;
    _available = await _speech.initialize(
      onStatus: (status) {
        if (status == 'listening') {
          _isStarting = false;
          _isListening = true;
        } else if (status == 'notListening' || status == 'done') {
          _isStarting = false;
          _isListening = false;
        }
        notifyListeners();
      },
      onError: (error) {
        _errorMessage = error.errorMsg;
        _isStarting = false;
        _isListening = false;
        _soundLevel = 0;
        notifyListeners();
      },
      debugLogging: false,
    );
    _initialized = true;
    notifyListeners();
    return _available;
  }

  Future<bool> startListening({required String localeId}) async {
    if (isListening) return true;

    _errorMessage = null;
    _recognizedText = '';
    _soundLevel = 0;
    final available = await initialize();
    if (!available) {
      _isStarting = false;
      _isListening = false;
      _errorMessage =
          'Speech recognition is not available on this device or browser.';
      notifyListeners();
      return false;
    }

    // Chrome on Android starts recognition asynchronously. Do not use the
    // plugin's immediate `isListening` value as proof that startup failed.
    _isStarting = true;
    _isListening = false;
    notifyListeners();

    try {
      await _speech.listen(
        onResult: _handleResult,
        onSoundLevelChange: _handleSoundLevel,
        listenOptions: SpeechListenOptions(
          localeId: localeId,
          // Keep recognition active through ordinary pauses. The user ends
          // the session explicitly with the stop button; this long timeout
          // is only a safety limit for abandoned sessions.
          listenFor: const Duration(minutes: 5),
          pauseFor: const Duration(minutes: 5),
          partialResults: true,
          listenMode: ListenMode.dictation,
        ),
      );

      // A successful listen() call means the request was accepted. The
      // browser's onStatus callback will update the actual listening state.
      // Returning _speech.isListening here creates a false failure on Web.
      return true;
    } catch (_) {
      _isStarting = false;
      _isListening = false;
      notifyListeners();
      rethrow;
    }
  }

  void _handleSoundLevel(double level) {
    _soundLevel = level;
    notifyListeners();
  }

  void _handleResult(SpeechRecognitionResult result) {
    _recognizedText = result.recognizedWords;
    if (_recognizedText.isNotEmpty) {
      // Receiving a transcript confirms that browser recognition started,
      // even if its status event was delayed or omitted.
      _isStarting = false;
      _isListening = true;
    }
    notifyListeners();
  }

  Future<void> stopListening() async {
    _isStarting = false;
    await _speech.stop();
    _isListening = false;
    _soundLevel = 0;
    notifyListeners();
  }

  Future<void> cancelListening() async {
    _isStarting = false;
    await _speech.cancel();
    _isListening = false;
    _soundLevel = 0;
    notifyListeners();
  }
}
