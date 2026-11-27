import 'package:drift/drift.dart';

import 'conversations.dart';

class Messages extends Table {
  IntColumn get id => integer().autoIncrement()();

  IntColumn get conversationId =>
      integer().references(Conversations, #id, onDelete: KeyAction.cascade)();

  TextColumn get role => text()();

  TextColumn get content => text()();

  DateTimeColumn get createdAt =>
      dateTime().clientDefault(() => DateTime.now())();

  TextColumn get status => text().withDefault(const Constant('sent'))();
}
