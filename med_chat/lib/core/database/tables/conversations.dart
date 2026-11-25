import 'package:drift/drift.dart';

class Conversations extends Table {
  IntColumn get id => integer().autoIncrement()();

  // Owner of this conversation.
  // Existing records will be assigned to the demo user.
  TextColumn get userId =>
      text().withDefault(const Constant('demo-user-001'))();

  TextColumn get title =>
      text().withDefault(const Constant('New conversation'))();

  DateTimeColumn get createdAt =>
      dateTime().clientDefault(() => DateTime.now())();

  DateTimeColumn get updatedAt =>
      dateTime().clientDefault(() => DateTime.now())();
}
