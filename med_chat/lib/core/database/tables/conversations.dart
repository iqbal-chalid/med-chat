import 'package:drift/drift.dart';

class Conversations extends Table {
  IntColumn get id => integer().autoIncrement()();

  // Owner of this conversation.
  // Existing records will be assigned to the demo user.
  TextColumn get userId =>
      text().withDefault(const Constant('demo-user-001'))();

  // Sequential session number within the owning user.
  // The default supports migration of existing records;
  // the migration will backfill their actual numbers.
  IntColumn get sessionNumber => integer().withDefault(const Constant(0))();

  TextColumn get title =>
      text().withDefault(const Constant('New conversation'))();

  DateTimeColumn get createdAt =>
      dateTime().clientDefault(() => DateTime.now())();

  DateTimeColumn get updatedAt =>
      dateTime().clientDefault(() => DateTime.now())();
}
