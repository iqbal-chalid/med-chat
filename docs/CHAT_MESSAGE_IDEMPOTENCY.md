# Chat Message Idempotency

**Status:** Implemented for the current SQLite development scope. Simultaneous first-time creation is a known SQLite concurrency limitation and is deferred until PostgreSQL migration.

**Last updated:** 12 December 2026

## 1. Contract

Flutter generates an RFC 4122 UUID v4 when a new USER message is created. The UUID is stored in Drift as `client_message_id` before the network request and must be reused for every retry of that logical message. Django retains its own `Message.id` as the server primary key.

The uniqueness scope is `(conversation, client_message_id)`. The field is nullable for historical messages and older API clients; current Flutter submissions send it. A client cannot change the key after the message has been created.

## 2. Flutter behavior

- `ChatCubit` creates the UUID using the secure UUID v4 helper.
- The UUID is also used as the stable local message identity.
- Drift persists `client_message_id` with the local USER message before the request is sent.
- `RemoteChatDataSource` includes `client_message_id` in the message POST body.
- Remote reconciliation matches the server USER message by `client_message_id`, not by message text.
- The Retry action resubmits the original `ChatMessage` and its original UUID; it does not generate a new key.
- If Django returns HTTP 202 with `PROCESSING`, `RemoteChatRepository` polls the transcript rather than submitting a new request.

Pending USER messages are persisted in Drift and processed by `ChatSyncService`. The service runs sequentially and can resume pending work when chat initializes, when network connectivity returns, when the app resumes, and after relevant chat operations. It is not a continuously running background worker: work is not guaranteed to execute while the application process is terminated, and a failed earlier message blocks later messages in that queue pass.

## 3. Server behavior

The message-create endpoint accepts USER messages only and performs idempotency checks inside a database transaction.

| Condition | Response | Behavior |
|---|---:|---|
| New key | `201 Created` | Create USER message as `PROCESSING`, run the coordinator, save ASSISTANT response, mark USER message `COMPLETED`. |
| Existing key, same payload, completed | `200 OK` | Return the existing USER message; do not run NLU/AI again. |
| Existing key, same payload, active processing lease | `202 Accepted` | Return the existing USER message with `PROCESSING` status. |
| Existing key, different role/content/payload | `409 Conflict` | Reject reuse of the idempotency key. |
| Existing key marked `FAILED` | Retry processing | Reuse the same USER message and UUID. |
| Existing `PROCESSING` key with expired lease | Retry processing | Reclaim the existing USER message and reuse the same UUID. |
| AI provider failure | `503 Service Unavailable` | Keep the USER message and mark it `FAILED`, so a later retry can reuse the same key. |

The `processing_status` values are `PROCESSING`, `COMPLETED`, and `FAILED`. `processing_started_at` is used to evaluate a five-minute processing lease. Historical messages default to `COMPLETED`.

## 4. Database constraint and migration

Django declares a conditional unique constraint named `unique_client_message_per_conversation` on `(conversation, client_message_id)` where `client_message_id IS NOT NULL`. This permits historical rows with a null client ID while preventing duplicate non-null keys within one conversation.

The idempotency migration is `chat.0006_message_idempotency`, dependent on the original chat migration `0005_conversationsequence_alter_conversation_options_and_more`. The migration adds:

- `client_message_id` (nullable UUID field);
- `processing_status` (choices and default `COMPLETED`);
- `processing_started_at` (nullable timestamp);
- the conditional unique constraint.

The original chat migration chain is retained; do not replace the initial migration with a reconstructed schema. For a normal development database, apply the repository migrations from the Django backend directory:

```bash
cd backends/django_chat
python manage.py migrate
```

The current chat migration chain includes `0006_message_idempotency` and `0007_message_reply_to`.

Flutter's current Drift schema version is 7. The earlier v5 upgrade added the nullable `client_message_id` column; v7 adds the nullable `reply_to` column. Existing records retain null values where no association was previously stored. After pulling the source, regenerate Drift output when required:

```bash
cd med_chat
dart run build_runner build --delete-conflicting-outputs
```

## 5. SQLite limitation and PostgreSQL follow-up

The current development database remains SQLite. SQLite does not provide effective row-level behavior for Django's `select_for_update()`. The sequential duplicate cases and a duplicate arriving while the original message is already processing have passed. However, the simultaneous first-submission test—two requests arriving together with the same new idempotency key—currently fails in the SQLite test environment with:

`django.db.utils.OperationalError: database table is locked: chat_message`

This is a known limitation, not a passing concurrency test. The current SQLite implementation is intentionally left unchanged; do not add SQLite-specific concurrency workarounds solely to make this test pass.

After migration to PostgreSQL, revisit:

1. Conversation row locking and transaction boundaries.
2. Unique-constraint conflict recovery and payload verification.
3. Simultaneous initial-submission integration tests using separate connections.
4. The processing lease and prevention of duplicate AI execution.
5. Lease renewal/heartbeat if AI processing can exceed the five-minute lease.

The five-minute lease currently has no heartbeat/renewal mechanism. If an original request is still running after its lease expires, another request may reclaim the message and start a second AI execution. This risk remains open for the PostgreSQL hardening phase.

## 6. Verification record

The following idempotency behaviors have been verified:

- Flutter generates and sends a client UUID; a live message was confirmed in Django with the same UUID.
- Sequential duplicate replay returns the original USER message and does not create another USER/ASSISTANT pair.
- Reusing the same UUID with different content returns HTTP 409 and creates no duplicate record.
- A duplicate arriving while the original is processing returns HTTP 202; the original request completes and the coordinator is called once.
- A FAILED message can be retried using the same UUID without creating a second USER message.
- SQLite introspection confirmed the partial unique index and its `client_message_id IS NOT NULL` predicate.
- The chat API module passed 20 tests before the simultaneous first-submission test was added.
- The full Django suite previously passed 54 tests; Flutter analysis reported no issues and all 30 Flutter tests passed in that verification session.

The simultaneous first-submission test is present as a deferred scenario and currently fails under the SQLite test environment. It must not be counted as passed. The earlier full-suite result predates that deferred test and should not be represented as a current green run of the exact latest test file.


## 7. Related message association

The idempotency key identifies a USER submission; it is separate from the persistent response relationship. Django now stores the ASSISTANT message's `reply_to` foreign key and exposes it in the API. Flutter stores the association in Drift and uses it to pair the response with its originating question. See [Persistent Reply Association](CHAT_MESSAGE_REPLY_ASSOCIATION.md) for the full contract and verification record.

## Conversation context manager status (16 December 2026)

The initial backend implementation now supports doctor-availability and pharmacy-hours task continuation, partial entity updates, task switching, reset detection, task timestamps/expiration, and doctor-entity provenance. Manual testing confirmed doctor date follow-ups, pharmacy weekday follow-ups, doctor-to-pharmacy switching, and switching back to doctor availability. The developer reported 9 passing context-switching tests and 2 passing pharmacy-service tests. Broader task coverage and lifecycle behavior remain in progress. See [Conversation Context Manager Next Phase](CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md) for the design, boundaries, examples, and acceptance tests.
