import 'package:drift/drift.dart' hide isNotNull;
import 'package:drift/native.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:med_chat/core/database/app_database.dart';
import 'package:med_chat/core/storage/storage_usage_service.dart';

void main() {
  group('StorageUsageService', () {
    late AppDatabase database;

    setUp(() {
      database = AppDatabase(NativeDatabase.memory());
    });

    tearDown(() async {
      await database.close();
    });

    test('estimates storage for the selected account only', () async {
      final firstConversation = await database.into(database.conversations).insert(
        ConversationsCompanion.insert(
          userId: const Value('account-1'),
          title: const Value('First chat'),
        ),
      );
      await database.into(database.messages).insert(
        MessagesCompanion.insert(
          conversationId: firstConversation,
          role: 'user',
          content: 'Hello',
        ),
      );

      final otherConversation = await database.into(database.conversations).insert(
        ConversationsCompanion.insert(
          userId: const Value('account-2'),
          title: const Value('Other chat'),
        ),
      );
      await database.into(database.messages).insert(
        MessagesCompanion.insert(
          conversationId: otherConversation,
          role: 'user',
          content: 'A much longer message belonging to another account',
        ),
      );

      await database.upsertAppointment({
        'remote_id': 'appointment-1',
        'booking_key': 'booking-key-1',
        'user_id': 'account-1',
        'assignment_id': 1,
        'doctor_name': 'Dr. Test',
        'facility_name': 'Test Clinic',
        'facility_address': 'Jakarta',
        'specialty_name': 'General Practice',
        'appointment_date': '2026-12-22',
        'scheduled_end_at': '2026-12-22T08:30:00+07:00',
        'start_time': '08:00',
        'end_time': '08:30',
        'consultation_fee': '100000',
        'status': 'CONFIRMED',
        'reason': 'Checkup',
        'patient_notes': '',
        'created_at': '2026-12-18T08:00:00',
        'updated_at': '2026-12-18T08:00:00',
      });

      final usage = await const StorageUsageService().load(
        database: database,
        userId: 'account-1',
      );

      expect(usage.chatBytes, greaterThan(0));
      expect(usage.appointmentBytes, greaterThan(0));
      expect(usage.userDataBytes, usage.chatBytes + usage.appointmentBytes);
      expect(usage.databaseBytes, isNotNull);
      expect(usage.databaseBytes, greaterThan(0));
    });
  });
}
