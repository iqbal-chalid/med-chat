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

The following specification items are **not yet implemented** in the current chat path: durable automatic retry scheduling, connectivity monitoring/triggered synchronization, a general-purpose operation queue for non-chat operations, remote deletion propagation, and complete incremental remote-history reconciliation. A pending local message is not automatically replayed after reconnect or app restart. Per-message idempotency is implemented, but it does not by itself constitute a complete synchronization manager.

The simultaneous first-submission scenario with the same idempotency key currently fails in the SQLite test environment with `database table is locked`. This concurrency case is deferred until PostgreSQL migration. See [Chat Message Idempotency](../CHAT_MESSAGE_IDEMPOTENCY.md) for the server contract, verification status, and follow-up work.
