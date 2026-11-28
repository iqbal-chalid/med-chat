import 'package:drift/drift.dart';

class ConversationSequences extends Table {
  // Each user has an independent session-number sequence.
  TextColumn get userId => text()();

  // The next session number to allocate.
  IntColumn get nextSessionNumber => integer()();

  @override
  Set<Column> get primaryKey => {userId};
}
