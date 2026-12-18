import 'dart:async';
import 'dart:js_interop';
import 'dart:math' as math;
import 'dart:typed_data';

import 'package:web/web.dart' as web;

abstract class VoiceLevelMonitorPlatform {
  Future<void> start(void Function(List<double> levels) onLevel);
  Future<void> stop();
}

VoiceLevelMonitorPlatform createVoiceLevelMonitor() =>
    _WebVoiceLevelMonitor();

class _WebVoiceLevelMonitor implements VoiceLevelMonitorPlatform {
  web.AudioContext? _audioContext;
  web.MediaStream? _stream;
  web.AnalyserNode? _analyser;
  Timer? _timer;
  bool _starting = false;

  @override
  Future<void> start(void Function(List<double> levels) onLevel) async {
    if (_starting || _stream != null) return;
    _starting = true;

    try {
      final mediaDevices = web.window.navigator.mediaDevices;
      final stream = await mediaDevices
          .getUserMedia(web.MediaStreamConstraints(audio: true.toJS))
          .toDart;
      _stream = stream;

      final context = web.AudioContext();
      _audioContext = context;

      final analyser = context.createAnalyser()
        ..fftSize = 256
        ..smoothingTimeConstant = 0.35;
      final source = context.createMediaStreamSource(stream);
      final mutedOutput = context.createGain()..gain.value = 0;

      source.connect(analyser);
      analyser.connect(mutedOutput);
      mutedOutput.connect(context.destination);
      await context.resume().toDart;

      _analyser = analyser;
      final samples = Uint8List(analyser.fftSize);
      final jsSamples = samples.toJS;

      _timer = Timer.periodic(const Duration(milliseconds: 50), (_) {
        final activeAnalyser = _analyser;
        if (activeAnalyser == null) return;

        activeAnalyser.getByteTimeDomainData(jsSamples);
        const barCount = 20;
        final levels = <double>[];
        final samplesPerBar = samples.length ~/ barCount;

        for (var bar = 0; bar < barCount; bar++) {
          var sumSquares = 0.0;
          final start = bar * samplesPerBar;
          for (var i = start; i < start + samplesPerBar; i++) {
            final centered = (samples[i] - 128) / 128;
            sumSquares += centered * centered;
          }
          final rms = math.sqrt(sumSquares / samplesPerBar);
          levels.add(((rms - 0.008) / 0.12).clamp(0.0, 1.0).toDouble());
        }

        onLevel(levels);
      });
    } catch (_) {
      await stop();
      rethrow;
    } finally {
      _starting = false;
    }
  }

  @override
  Future<void> stop() async {
    _timer?.cancel();
    _timer = null;
    _analyser = null;

    final stream = _stream;
    _stream = null;
    if (stream != null) {
      for (final track in stream.getTracks().toDart) {
        track.stop();
      }
    }

    final context = _audioContext;
    _audioContext = null;
    if (context != null) {
      await context.close().toDart;
    }
  }
}
