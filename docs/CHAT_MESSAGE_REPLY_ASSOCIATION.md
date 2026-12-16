# Persistent Chat Message Reply Association

**Status:** Implemented and manually verified across online messaging, offline synchronization, API responses, and application restart.  
**Last updated:** 12 December 2026

## 1. Purpose

A chat response must remain associated with the USER message that caused it. Chronological adjacency alone is not a durable relationship: retries, synchronization, transcript refreshes, or later message insertion can make positional pairing ambiguous. MedChat now stores this relationship explicitly.

This relationship is distinct from `client_message_id`:

- `client_message_id` identifies a client submission for idempotency and retry safety.
- `reply_to` identifies the USER message answered by an ASSISTANT message.

## 2. Django data model and API

`Message.reply_to` is a nullable self-referencing foreign key. The relationship uses `SET_NULL` when the referenced USER message is deleted. It is nullable to preserve compatibility with historical messages and message paths that predate this feature.

When the message-create flow successfully creates an ASSISTANT response, it assigns the originating USER record:

```python
reply_to=user_message
```

`MessageSerializer` exposes `reply_to` as a read-only UUID field. A USER message normally returns `reply_to: null`; a newly generated ASSISTANT message returns the UUID of the USER message it answers. The client cannot submit or override this field.

The Django migration is `apps.chat.migrations.0007_message_reply_to` (`chat.0007_message_reply_to`).

## 3. Flutter and Drift behavior

- `ChatMessage.replyTo` is a nullable local message ID.
- The Drift `Messages` table stores nullable `replyTo` in schema version 7.
- The v6-to-v7 migration is additive; existing messages remain valid and have a null association until a relationship can be resolved.
- The remote repository reads the API `reply_to` UUID and resolves it to the stable local USER message ID before persisting the ASSISTANT message.
- An explicit server-provided association takes precedence. For older API responses without `reply_to`, the repository retains a chronological compatibility fallback for the existing sequential transcript flow.
- `MessageList` groups responses using the persisted relationship and retains fallback handling for legacy unlinked messages.

The generated Drift file should be regenerated after changing database declarations:

```bash
cd med_chat
dart run build_runner build --delete-conflicting-outputs
```

## 4. Verification record

### Automated checks reported by the user

- Drift database tests: 5 passed, including migration and close/reopen persistence coverage.
- Drift repository tests: 6 passed.
- Message-list widget test: 1 passed.
- Full Flutter test suite: 50 passed.
- `flutter analyze`: no issues found.
- Django migration `chat.0007_message_reply_to`: applied successfully.
- `python manage.py makemigrations --check --dry-run`: no changes detected.
- `python manage.py test apps.chat.tests.test_message_api.MessageAPITests`: 19 tests passed.

### Manual end-to-end checks

- Online USER messages received ASSISTANT responses with matching `reply_to` UUIDs.
- Messages submitted while Django was unavailable were synchronized after the backend restarted; each ASSISTANT response referenced the correct USER message.
- The user inspected the API response and confirmed that the `reply_to` UUID matched the originating USER message UUID.
- After a full Flutter application restart, the message pairs remained correctly associated.

The Django database/API inspection also showed that older messages may have `reply_to: null`. This is expected for legacy records; the new relationship is guaranteed for messages created through the updated assistant-response path, not retroactively backfilled for all historical conversations.

## 5. Boundaries and follow-up

- The relationship is one assistant response to its initiating USER message in the current chat flow; it is not a general threaded-reply or branching-conversation protocol.
- Legacy messages without `reply_to` continue through the compatibility fallback. A historical backfill has not been implemented.
- This feature does not resolve the separate SQLite simultaneous-first-submission limitation for idempotency. That concurrency scenario remains deferred until PostgreSQL migration and validation.

## Related documentation

- [Chat Message Idempotency](CHAT_MESSAGE_IDEMPOTENCY.md)
- [Flutter Client Guide](med_chat/README.md)
- [Django Chat Backend Guide](backends/django_chat/README.md)
- [Project Overview](PROJECT_OVERVIEW.md)
- [Development Roadmap](DEVELOPMENT_ROADMAP.md)

## Conversation context manager status (16 December 2026)

The initial backend implementation now supports doctor-availability and pharmacy-hours task continuation, partial entity updates, task switching, reset detection, task timestamps/expiration, and doctor-entity provenance. Manual testing confirmed doctor date follow-ups, pharmacy weekday follow-ups, doctor-to-pharmacy switching, and switching back to doctor availability. The developer reported 9 passing context-switching tests and 2 passing pharmacy-service tests. Broader task coverage and lifecycle behavior remain in progress. See [Conversation Context Manager Next Phase](CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md) for the design, boundaries, examples, and acceptance tests.
