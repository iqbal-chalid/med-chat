import 'package:drift/drift.dart';

import 'conversations.dart';

class Messages extends Table {
  // Local database identifier.
  IntColumn get id => integer().autoIncrement()();

  IntColumn get conversationId =>
      integer().references(Conversations, #id, onDelete: KeyAction.cascade)();

  TextColumn get role => text()();

  TextColumn get content => text()();

  // Django message ID.
  // Null until the message has been synchronized.
  TextColumn get remoteId => text().nullable()();

  // Client-generated UUID. Persisted locally so retries reuse the same key.
  TextColumn get clientMessageId => text().nullable()();

  // Stable local identifier of the user message this assistant response answers.
  TextColumn get replyTo => text().nullable()();

  // pending: waiting to be synchronized.
  // synced: successfully synchronized with Django.
  TextColumn get syncStatus => text().withDefault(const Constant('pending'))();

  DateTimeColumn get createdAt =>
      dateTime().clientDefault(() => DateTime.now())();

  // Existing message status; retained for compatibility.
  TextColumn get status => text().withDefault(const Constant('sent'))();

  // Server-side AI processing lifecycle, persisted for restart recovery.
  TextColumn get processingStatus =>
      text().withDefault(const Constant('COMPLETED'))();

  // Local synchronization diagnostics. These do not replace syncStatus.
  IntColumn get syncAttempts => integer().withDefault(const Constant(0))();

  DateTimeColumn get lastSyncAttemptAt => dateTime().nullable()();

  TextColumn get lastSyncError => text().nullable()();
}
