import 'package:flutter/foundation.dart';
import 'package:flutter_tts/flutter_tts.dart';

/// Thin platform adapter around Android/iOS/browser speech synthesis.
class TextToSpeechService extends ChangeNotifier {
  TextToSpeechService._() {
    _tts.setStartHandler(() {
      _isSpeaking = true;
      notifyListeners();
    });
    _tts.setCompletionHandler(() {
      _isSpeaking = false;
      notifyListeners();
    });
    _tts.setCancelHandler(() {
      _isSpeaking = false;
      notifyListeners();
    });
    _tts.setErrorHandler((_) {
      _isSpeaking = false;
      notifyListeners();
    });
  }

  static final TextToSpeechService instance = TextToSpeechService._();

  final FlutterTts _tts = FlutterTts();
  bool _configured = false;
  bool _isSpeaking = false;

  bool get isSpeaking => _isSpeaking;

  Future<void> _configure() async {
    if (_configured) return;
    await _tts.setSpeechRate(0.48);
    await _tts.setVolume(1.0);
    await _tts.setPitch(1.0);
    _configured = true;
  }

  Future<void> speak(String text, {required String localeId}) async {
    final cleanText = _removeMarkdown(text);
    if (cleanText.isEmpty) return;
    await stop();
    await _configure();
    await _tts.setLanguage(localeId);
    await _tts.speak(cleanText);
  }

  Future<void> stop() async {
    await _tts.stop();
    _isSpeaking = false;
    notifyListeners();
  }

  String _removeMarkdown(String value) {
    return value
        .replaceAllMapped(
          RegExp(r'\[([^\]]+)\]\([^)]+\)'),
          (match) => match.group(1) ?? '',
        )
        .replaceAll(RegExp(r'[`*_~>#]'), '')
        .replaceAll(RegExp(r'\s+'), ' ')
        .trim();
  }
}
