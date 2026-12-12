import 'dart:async';

import 'package:connectivity_plus/connectivity_plus.dart';

/// Watches network-interface changes and requests a sync when connectivity
/// becomes available. A successful API request remains the authority on
/// whether synchronization actually succeeds.
class ConnectivitySyncMonitor {
  factory ConnectivitySyncMonitor({
    required Stream<List<ConnectivityResult>> connectivityChanges,
    required Future<List<ConnectivityResult>> Function() checkConnectivity,
    required Future<void> Function() onReconnect,
    void Function(Object error, StackTrace stackTrace)? onError,
  }) {
    return ConnectivitySyncMonitor._(
      connectivityChanges,
      checkConnectivity,
      onReconnect,
      onError,
    );
  }

  ConnectivitySyncMonitor._(
    this._connectivityChanges,
    this._checkConnectivity,
    this._onReconnect,
    this._onError,
  );

  final Stream<List<ConnectivityResult>> _connectivityChanges;
  final Future<List<ConnectivityResult>> Function() _checkConnectivity;
  final Future<void> Function() _onReconnect;
  final void Function(Object error, StackTrace stackTrace)? _onError;

  StreamSubscription<List<ConnectivityResult>>? _subscription;
  bool? _hasConnectivity;

  Future<void> start() async {
    if (_subscription != null) return;

    _subscription = _connectivityChanges.listen(
      (results) => unawaited(_handle(results)),
      onError: (Object error, StackTrace stackTrace) {
        _onError?.call(error, stackTrace);
      },
    );

    await refresh();
  }

  /// Re-checks connectivity, for example when the app returns to foreground.
  ///
  /// Android may not deliver connectivity broadcasts while an app is in the
  /// background, so resume checks force a sync when a network is available.
  Future<void> refresh({bool forceSync = false}) async {
    try {
      final results = await _checkConnectivity();
      await _handle(results, forceSync: forceSync);
    } catch (error, stackTrace) {
      _onError?.call(error, stackTrace);
    }
  }

  Future<void> _handle(
    List<ConnectivityResult> results, {
    bool forceSync = false,
  }) async {
    // Bluetooth alone is not treated as a network path for API requests.
    final hasConnectivity = results.any(
      (result) =>
          result != ConnectivityResult.none &&
          result != ConnectivityResult.bluetooth,
    );

    final shouldSync =
        hasConnectivity && (forceSync || _hasConnectivity != true);

    _hasConnectivity = hasConnectivity;

    if (!shouldSync) return;

    try {
      await _onReconnect();
    } catch (error, stackTrace) {
      _onError?.call(error, stackTrace);
    }
  }

  Future<void> dispose() async {
    await _subscription?.cancel();
    _subscription = null;
  }
}
