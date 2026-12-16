# Offline and Synchronization Specification

## Principle

MedChat is designed offline-first for availability while keeping the backend authoritative for business state.

## Flutter responsibilities
- Persist useful application data locally.
- Cache configuration and reference data.
- Support local review and input where the operation permits it.
- Queue eligible operations durably across app restarts.
- Monitor connectivity and coordinate synchronization.
- Clearly distinguish pending local work from server-confirmed results.

## Backend authority
Django remains authoritative for business rules, authorization, transactions, workflow state, and final operation results. Connectivity to a network does not guarantee that the backend is reachable.

## Data categories
Local data may include published configuration/reference data, user/application data, pending input, and queued operations. Sensitive local data must be protected and separated by account.

## Synchronization
A Sync Manager coordinates uploads and downloads, incremental updates, and recovery. Queued operations use stable operation IDs and idempotency protections to prevent duplicate effects. Retry policies distinguish transient failures from permanent failures. Pending queues survive process termination and network interruption.

## Chat and workflows offline
Users may view cached conversations and messages and compose local messages marked as pending. The client must not imply that the backend or AI has acknowledged them. AI inference is generally online. Workflow users may review cached information and prepare selections or inputs where supported; Actions, authoritative transitions, and transactions may require connectivity.

## State and conflicts
The client distinguishes last known backend state, local edits, pending operations, and latest confirmed state. When a conflict occurs, backend authority governs business state; the client may accept the returned state, reject a local change, request additional input, or ask for user intervention.

## Security
Offline storage, tokens, account separation, logout behavior, and cleanup require explicit policies. Repositories should hide persistence and synchronization mechanics behind provider-neutral contracts.

**Local-first for availability. Backend-authoritative for business state. Reliable synchronization for continuity.**


## Current implementation status (12 December 2026)

The specification above describes the target synchronization behavior, not the complete delivered capability. The Flutter client has Drift-backed local chat persistence and a `ChatCoordinator` that writes a USER message locally before attempting the Django request. Each new USER message receives a client-generated UUID v4 persisted as `client_message_id`. Django enforces per-conversation uniqueness and handles duplicate, processing, failed, and conflicting submissions. Flutter reconciles the remote USER message by this UUID, and the manual Retry action reuses the original key. When the server reports active processing, Flutter polls the transcript.

The current chat path includes a durable, chat-specific synchronization service. It stores pending USER messages and deletion tombstones locally, processes them sequentially, and is triggered on chat initialization, connectivity restoration, app resume, and relevant chat operations. The following specification items are **not yet implemented**: a continuously scheduled background worker while the app is terminated, a general-purpose operation queue for non-chat operations, and complete incremental remote-history reconciliation. Network availability only triggers an attempt; successful API communication determines whether synchronization actually succeeds. Pending local chat work is eligible for retry after connectivity restoration and is resumed when chat initializes after an app restart; it is not guaranteed to execute while the app process is terminated. Per-message idempotency and persistent assistant-to-user reply association are implemented, but they do not by themselves constitute a complete synchronization manager. The server stores `reply_to` on each new ASSISTANT response, returns it through the message API, and Flutter persists the resolved relationship in Drift schema v7. Offline-synchronized exchanges and pairing after a full app restart have been manually verified.

The simultaneous first-submission scenario with the same idempotency key currently fails in the SQLite test environment with `database table is locked`. This concurrency case is deferred until PostgreSQL migration. See [Chat Message Idempotency](../CHAT_MESSAGE_IDEMPOTENCY.md) for the server contract, verification status, and follow-up work.


See [Persistent Reply Association](../CHAT_MESSAGE_REPLY_ASSOCIATION.md) for the message-level relationship and [Chat Message Idempotency](../CHAT_MESSAGE_IDEMPOTENCY.md) for duplicate-safe submission semantics.

## Conversation context manager status (16 December 2026)

The initial backend implementation now supports doctor-availability and pharmacy-hours task continuation, partial entity updates, task switching, reset detection, task timestamps/expiration, and doctor-entity provenance. Manual testing confirmed doctor date follow-ups, pharmacy weekday follow-ups, doctor-to-pharmacy switching, and switching back to doctor availability. The developer reported 9 passing context-switching tests and 2 passing pharmacy-service tests. Broader task coverage and lifecycle behavior remain in progress. See [Conversation Context Manager Next Phase](../CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md) for the design, boundaries, examples, and acceptance tests.
