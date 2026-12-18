import 'voice_level_monitor_stub.dart'
    if (dart.library.html) 'voice_level_monitor_web.dart' as implementation;

/// Provides microphone amplitude independently of speech recognition callbacks.
class VoiceLevelMonitor {
  VoiceLevelMonitor() : _delegate = implementation.createVoiceLevelMonitor();

  final implementation.VoiceLevelMonitorPlatform _delegate;

  Future<void> start(void Function(List<double> levels) onLevel) =>
      _delegate.start(onLevel);

  Future<void> stop() => _delegate.stop();
}
