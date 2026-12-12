# MedChat Phase 1 — Persistence and Recovery

This patch is based on `med-chat(20261212-024336).zip`.

## Files

Copy the `med_chat/` directory from this patch into the project root, allowing the four source files to overwrite their existing counterparts.

## Changes

- Drift schema version 6 adds persisted `processingStatus`, `syncAttempts`, `lastSyncAttemptAt`, and `lastSyncError` to messages.
- Existing pending user messages are migrated to `PROCESSING` rather than incorrectly appearing completed.
- Added ordered, account-scoped pending-message retrieval, excluding conversations marked `pending_delete`.
- Added APIs to record synchronization attempts and failure diagnostics without clearing the pending state.
- Remote transcript reconciliation no longer erases a local `clientMessageId` when the API omits it.
- Remote message matching is scoped to its local conversation.
- Remote transcript processing status is persisted and returned by `getMessages()`.
- Conversation deletion is recorded locally before attempting remote deletion. Failed remote deletions retain a tombstone.
- Remote conversation refreshes no longer resurrect conversations with a pending deletion tombstone.

## Required local steps

The generated `app_database.g.dart` is intentionally not included. Regenerate it from the updated Drift schema:

```bash
dart run build_runner build
flutter analyze
flutter test
```

The old `--delete-conflicting-outputs` option is omitted because the installed build_runner reports it as removed.

## Scope note

This is Phase 1 persistence/recovery groundwork. It does not yet add the Phase 2 synchronization worker, connectivity listener, startup/resume triggers, or automatic retry loop. The new repository methods are intended for that service.

The December 12 backup did not include `med_chat/test/`, so this patch does not claim new automated tests were added or executed. Include `med_chat/test/` in future ZIP backups so tests can be reviewed and updated alongside source changes.
