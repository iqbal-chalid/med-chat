MedChat assistant-response reconciliation regression patch

Based on: med-chat(20261212-043547).zip

Files to replace:
1. med_chat/lib/features/chat/data/repositories/drift_chat_repository.dart
2. med_chat/test/features/chat/data/repositories/chat_sync_service_test.dart

Changes:
- Reconciliation updates the complete existing message record (role, content,
  timestamp, remote ID, sync status and processing status) instead of only
  updating synchronization metadata.
- The sync-service fake remote now supports a cumulative server transcript
  containing both user and assistant messages.
- Adds a regression test for two pending questions with two distinct assistant
  answers, then replays the complete transcript to verify no duplicate answers
  are inserted.

Apply by extracting this archive into the repository root and overwriting the
matching files. No database migration is required.

Validation commands (run from med_chat/):
  dart format lib/features/chat/data/repositories/drift_chat_repository.dart test/features/chat/data/repositories/chat_sync_service_test.dart
  flutter test test/features/chat/data/repositories/chat_sync_service_test.dart
  flutter test test/features/chat/data/repositories/drift_chat_repository_test.dart
  flutter analyze
  flutter test

This patch has not been executed in the user's Flutter environment. Please
report the test output before treating it as validated.
