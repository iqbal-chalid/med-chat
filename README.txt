MedChat Markdown rendering - Step 1

Replace the files under med_chat/ with the included files.
Then run from the med_chat directory:

  flutter pub get
  flutter test test/features/chat/presentation/widgets/message_list_test.dart
  flutter analyze

Assistant messages are rendered as Markdown. User messages and error messages remain plain text.
The original Markdown string remains the stored message content, so Drift persistence and conversation history do not require a database migration.
