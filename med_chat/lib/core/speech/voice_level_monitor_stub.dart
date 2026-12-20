import 'dart:async';
import 'dart:math' as math;

import 'speech_to_text_service.dart';

/// Native voice-level monitor.
///
/// On Android and other non-web platforms, speech_to_text already receives
/// microphone RMS updates through its onSoundLevelChange callback. Reuse those
/// values here instead of opening a second microphone stream.
abstract class VoiceLevelMonitorPlatform {
  Future<void> start(void Function(List<double> levels) onLevel);
  Future<void> stop();
}

VoiceLevelMonitorPlatform createVoiceLevelMonitor() =>
    _SpeechRecognitionVoiceLevelMonitor();

class _SpeechRecognitionVoiceLevelMonitor
    implements VoiceLevelMonitorPlatform {
  static const int _barCount = 20;
  static const Duration _updateInterval = Duration(milliseconds: 50);

  final SpeechToTextService _speech = SpeechToTextService.instance;

  Timer? _timer;
  void Function(List<double> levels)? _onLevel;
  double _amplitude = 0;
  double _phase = 0;
  bool _listeningToSpeech = false;

  @override
  Future<void> start(void Function(List<double> levels) onLevel) async {
    if (_listeningToSpeech) return;

    _listeningToSpeech = true;
    _onLevel = onLevel;
    _amplitude = _normalizeSoundLevel(_speech.soundLevel);
    _speech.addListener(_handleSpeechChanged);
    _emitLevels();

    _timer = Timer.periodic(_updateInterval, (_) {
      if (!_listeningToSpeech) return;
      _phase += 0.42;
      _emitLevels();
    });
  }

  void _handleSpeechChanged() {
    _amplitude = _normalizeSoundLevel(_speech.soundLevel);
  }

  /// Android reports RMS values on an approximately 0..10 scale. Some other
  /// native speech-recognition implementations report negative dB values.
  /// Normalize both forms to the 0..1 range used by the waveform widget.
  double _normalizeSoundLevel(double value) {
    if (!value.isFinite) return 0;
    if (value > 0) return (value / 10).clamp(0.0, 1.0).toDouble();
    if (value < 0) return ((value + 60) / 60).clamp(0.0, 1.0).toDouble();
    return 0;
  }

  void _emitLevels() {
    final callback = _onLevel;
    if (callback == null) return;

    final levels = List<double>.generate(_barCount, (index) {
      // Give each bar a different phase so speech produces a moving waveform
      // rather than twenty bars that all rise and fall together.
      final wave = (math.sin((index * 0.72) + _phase).abs() * 0.72) + 0.28;
      final level = _amplitude * wave;
      return level < 0.025 ? 0.025 : level.clamp(0.0, 1.0).toDouble();
    });

    callback(levels);
  }

  @override
  Future<void> stop() async {
    if (_listeningToSpeech) {
      _speech.removeListener(_handleSpeechChanged);
    }
    _listeningToSpeech = false;
    _timer?.cancel();
    _timer = null;
    _onLevel = null;
    _amplitude = 0;
    _phase = 0;
  }
}
