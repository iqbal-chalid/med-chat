import 'package:flutter_test/flutter_test.dart';
import 'package:med_chat/core/genui/catalog/genui_catalog.dart';
import 'package:med_chat/core/genui/processor/genui_processor.dart';

void main() {
  group('GenUiCatalog', () {
    test('registers the appointment booking components', () {
      expect(GenUiCatalog.supports('specialty_picker'), isTrue);
      expect(GenUiCatalog.supports('doctor_picker'), isTrue);
      expect(GenUiCatalog.supports('appointment_date_picker'), isTrue);
      expect(GenUiCatalog.supports('time_slot_picker'), isTrue);
      expect(GenUiCatalog.supports('booking_summary'), isTrue);
      expect(GenUiCatalog.supports('confirm_booking_button'), isTrue);
    });

    test('rejects unregistered component types', () {
      expect(GenUiCatalog.supports('arbitrary_script'), isFalse);
      expect(GenUiCatalog.supports('unknown_widget'), isFalse);
    });
  });

  group('GenUiProcessor', () {
    test('keeps only allowlisted component definitions', () {
      final result = GenUiProcessor().process({
        'protocol_version': '1.0',
        'components': [
          {'id': 'specialty', 'type': 'specialty_picker', 'props': {'label': 'Specialty'}},
          {'id': 'unsafe', 'type': 'arbitrary_script', 'props': {}},
        ],
      });

      expect(result.keys, contains('specialty'));
      expect(result.keys, isNot(contains('unsafe')));
      expect(result['specialty']?['props'], {'label': 'Specialty'});
    });

    test('rejects unsupported protocol versions', () {
      expect(
        () => GenUiProcessor().process({'protocol_version': '99.0', 'components': []}),
        throwsA(isA<FormatException>()),
      );
    });
  });
}
