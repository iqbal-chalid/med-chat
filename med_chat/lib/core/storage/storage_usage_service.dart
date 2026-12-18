import 'package:drift/drift.dart';

import '../database/app_database.dart';

class StorageUsageSummary {
  const StorageUsageSummary({
    required this.chatBytes,
    required this.appointmentBytes,
    required this.databaseBytes,
  });

  final int chatBytes;
  final int appointmentBytes;
  final int? databaseBytes;

  int get userDataBytes => chatBytes + appointmentBytes;
}

class StorageUsageService {
  const StorageUsageService();

  Future<StorageUsageSummary> load({
    required AppDatabase database,
    required String userId,
  }) async {
    final chatRow = await database.customSelect(
      '''
      SELECT
        COALESCE((
          SELECT SUM(LENGTH(CAST(m.content AS BLOB)))
          FROM messages m
          INNER JOIN conversations cm ON cm.id = m.conversation_id
          WHERE cm.user_id = ? AND cm.sync_status != 'pending_delete'
        ), 0) +
        COALESCE((
          SELECT SUM(LENGTH(CAST(c.title AS BLOB)))
          FROM conversations c
          WHERE c.user_id = ? AND c.sync_status != 'pending_delete'
        ), 0) AS bytes
      ''',
      variables: [
        Variable.withString(userId),
        Variable.withString(userId),
      ],
    ).getSingle();

    final appointmentRow = await database.customSelect(
      '''
      SELECT COALESCE(SUM(
        LENGTH(CAST(doctor_name AS BLOB)) +
        LENGTH(CAST(facility_name AS BLOB)) +
        LENGTH(CAST(facility_address AS BLOB)) +
        LENGTH(CAST(specialty_name AS BLOB)) +
        LENGTH(CAST(reason AS BLOB)) +
        LENGTH(CAST(patient_notes AS BLOB))
      ), 0) AS bytes
      FROM appointments
      WHERE user_id = ?
      ''',
      variables: [Variable.withString(userId)],
    ).getSingle();

    int? databaseBytes;
    try {
      final pageCount = await database.customSelect('PRAGMA page_count').getSingle();
      final pageSize = await database.customSelect('PRAGMA page_size').getSingle();
      databaseBytes =
          pageCount.read<int>('page_count') * pageSize.read<int>('page_size');
    } catch (_) {
      // Some database backends do not expose SQLite PRAGMA metadata.
      databaseBytes = null;
    }

    return StorageUsageSummary(
      chatBytes: chatRow.read<int>('bytes'),
      appointmentBytes: appointmentRow.read<int>('bytes'),
      databaseBytes: databaseBytes,
    );
  }
}

String formatStorageBytes(int bytes) {
  if (bytes < 1024) return '$bytes B';
  if (bytes < 1024 * 1024) return '${(bytes / 1024).toStringAsFixed(1)} KB';
  if (bytes < 1024 * 1024 * 1024) {
    return '${(bytes / (1024 * 1024)).toStringAsFixed(1)} MB';
  }
  return '${(bytes / (1024 * 1024 * 1024)).toStringAsFixed(2)} GB';
}
