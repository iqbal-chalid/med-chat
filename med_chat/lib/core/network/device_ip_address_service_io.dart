import 'dart:io';

Future<List<String>> getDeviceIpAddresses() async {
  final interfaces = await NetworkInterface.list(
    includeLoopback: false,
    type: InternetAddressType.IPv4,
  );

  final addresses = <String>[];
  for (final interface in interfaces) {
    for (final address in interface.addresses) {
      if (address.type == InternetAddressType.IPv4 &&
          !address.isLoopback &&
          !address.isLinkLocal) {
        addresses.add('${interface.name}: ${address.address}');
      }
    }
  }

  addresses.sort((a, b) {
    final aWifi = a.toLowerCase().contains('wlan');
    final bWifi = b.toLowerCase().contains('wlan');
    if (aWifi == bWifi) return a.compareTo(b);
    return aWifi ? -1 : 1;
  });

  return addresses.toSet().toList();
}
