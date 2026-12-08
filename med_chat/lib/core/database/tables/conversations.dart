import 'package:drift/drift.dart';

class Conversations extends Table {
  // Local database identifier.
  IntColumn get id => integer().autoIncrement()();

  // Owner of this conversation.
  // Retained for compatibility with existing local records.
  TextColumn get userId =>
      text().withDefault(const Constant('demo-user-001'))();

  // Django conversation ID.
  // Null until the conversation has been created on the server.
  TextColumn get remoteId => text().nullable()();

  // Sequential session number within the owning user.
  IntColumn get sessionNumber => integer().withDefault(const Constant(0))();

  TextColumn get title =>
      text().withDefault(const Constant('New conversation'))();

  // pending: waiting to be synchronized.
  // synced: successfully synchronized with Django.
  TextColumn get syncStatus => text().withDefault(const Constant('pending'))();

  DateTimeColumn get createdAt =>
      dateTime().clientDefault(() => DateTime.now())();

  DateTimeColumn get updatedAt =>
      dateTime().clientDefault(() => DateTime.now())();
}
