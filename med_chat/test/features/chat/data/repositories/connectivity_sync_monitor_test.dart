import 'dart:async';

import 'package:connectivity_plus/connectivity_plus.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:med_chat/features/chat/data/repositories/connectivity_sync_monitor.dart';

void main() {
  group('ConnectivitySyncMonitor', () {
    late StreamController<List<ConnectivityResult>> connectivityChanges;
    late List<ConnectivityResult> currentConnectivity;
    late int syncRequests;
    late ConnectivitySyncMonitor monitor;

    setUp(() {
      connectivityChanges =
          StreamController<List<ConnectivityResult>>.broadcast();
      currentConnectivity = [ConnectivityResult.none];
      syncRequests = 0;

      monitor = ConnectivitySyncMonitor(
        connectivityChanges: connectivityChanges.stream,
        checkConnectivity: () async => currentConnectivity,
        onReconnect: () async {
          syncRequests++;
        },
      );
    });

    tearDown(() async {
      await monitor.dispose();
      await connectivityChanges.close();
    });

    test('starts synchronization when initially connected', () async {
      currentConnectivity = [ConnectivityResult.wifi];

      await monitor.start();

      expect(syncRequests, 1);
    });

    test('starts synchronization when connectivity returns', () async {
      await monitor.start();
      expect(syncRequests, 0);

      connectivityChanges.add([ConnectivityResult.wifi]);
      await Future<void>.delayed(Duration.zero);

      expect(syncRequests, 1);
    });

    test(
      'does not request another sync for repeated connected events',
      () async {
        await monitor.start();

        connectivityChanges.add([ConnectivityResult.wifi]);
        await Future<void>.delayed(Duration.zero);
        connectivityChanges.add([ConnectivityResult.wifi]);
        await Future<void>.delayed(Duration.zero);

        expect(syncRequests, 1);
      },
    );

    test('requests synchronization again after offline then online', () async {
      currentConnectivity = [ConnectivityResult.wifi];
      await monitor.start();
      expect(syncRequests, 1);

      connectivityChanges.add([ConnectivityResult.none]);
      await Future<void>.delayed(Duration.zero);
      connectivityChanges.add([ConnectivityResult.mobile]);
      await Future<void>.delayed(Duration.zero);

      expect(syncRequests, 2);
    });

    test('forces a sync check when the app resumes', () async {
      currentConnectivity = [ConnectivityResult.wifi];
      await monitor.start();
      expect(syncRequests, 1);

      await monitor.refresh(forceSync: true);

      expect(syncRequests, 2);
    });

    test('does not treat Bluetooth-only connectivity as online', () async {
      currentConnectivity = [ConnectivityResult.bluetooth];

      await monitor.start();

      expect(syncRequests, 0);
    });
  });
}
