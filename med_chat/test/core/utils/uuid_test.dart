import 'package:flutter_test/flutter_test.dart';
import 'package:med_chat/core/utils/uuid.dart';

void main() {
  test('generates RFC 4122 version 4 UUIDs', () {
    final first = generateUuidV4();
    final second = generateUuidV4();
    final pattern = RegExp(
      r'^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$',
    );

    expect(pattern.hasMatch(first), isTrue);
    expect(pattern.hasMatch(second), isTrue);
    expect(first, isNot(second));
  });
}
