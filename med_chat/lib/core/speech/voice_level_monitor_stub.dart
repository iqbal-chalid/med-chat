abstract class VoiceLevelMonitorPlatform {
  Future<void> start(void Function(List<double> levels) onLevel);
  Future<void> stop();
}

VoiceLevelMonitorPlatform createVoiceLevelMonitor() =>
    _UnsupportedVoiceLevelMonitor();

class _UnsupportedVoiceLevelMonitor implements VoiceLevelMonitorPlatform {
  @override
  Future<void> start(void Function(List<double> levels) onLevel) async {}

  @override
  Future<void> stop() async {}
}
