# Error Handling and Observability Specification

## Purpose

Define consistent handling of failures across Flutter, backend APIs, AI providers, Actions, workflows, and synchronization. Errors should be diagnosable without exposing secrets or internal implementation details to users.

## Error categories
Classify errors by source and recoverability, including validation/input errors, authentication and authorization failures, network/connectivity failures, backend/service failures, AI-provider failures, Action failures, workflow failures, synchronization/conflict failures, unsupported protocol/component errors, and unexpected internal errors.

## Responsibility boundaries
The backend owns authoritative classification for server operations and returns stable machine-readable error information. Flutter handles presentation, local retry affordances, connectivity state, and safe fallbacks. AI-provider errors are translated by the backend into application-level outcomes; provider-specific messages should not leak directly to the client.

## User-facing behavior
Messages should be concise, actionable, and appropriate to the user's task. Do not expose stack traces, prompts, tokens, SQL, internal URLs, or sensitive diagnostics. Preserve user-entered data when safe. Distinguish an operation that was not submitted from one that may have been processed but whose response was lost.

## Actions and workflows
Action outcomes distinguish business-level rejection, validation/authorization failure, transient execution error, and permanent failure. A recoverable Action failure should not automatically terminate its workflow. Workflow state changes must be consistent and observable. Retries of state-changing operations require idempotency protections.

## AI failures
Handle provider unavailability, timeout, malformed output, and model errors. The backend should preserve already-saved user input where appropriate and provide a clear retry/resume path without duplicating messages or effects.

## Logging and diagnostics
Use structured logs with correlation/request IDs and relevant user/session/workflow/Action identifiers where safe. Record operational events and timing for API requests, AI calls, Action execution, workflow transitions, and synchronization. Avoid logging credentials, tokens, full sensitive prompts, or unnecessary personal data.

## Monitoring and recovery
Provide service health checks and monitoring for error rates, latency, provider availability, queue backlog, and failed synchronization. Retry only transient failures with bounded/backoff policies. Permanent failures should surface clearly and should not loop indefinitely.

## Future technical design
Exact error codes, response schemas, log fields, tracing infrastructure, alert thresholds, retention, and monitoring stack will be defined during implementation.
## Development console logging update (8 December 2026)

The Django chat development console uses a compact, color-coded presentation to make the NLU-versus-AI path visible during manual mobile testing:

| Event | Preferred presentation |
|---|---|
| Incoming user question | Light cyan/blue question line: `[CHAT] ------- Question : ...` |
| NLU-generated reply | Green `[CHAT] [NLU]` label and elapsed reply time |
| AI/Gemma-generated reply | Yellow `[CHAT] [AI]` label and elapsed reply time |
| Error | Red |
| Other diagnostics | Default terminal color |

The concise completion format is `[CHAT] [NLU] Reply in ... secs` or `[CHAT] [AI] Reply in ... secs`. The incoming question line replaces the previous request-received log. The verbose history-prepared, coordinated-response-generated, and message-exchange-completed lines were removed from the preferred console view to reduce noise. A request-finished duration may remain useful for separating total HTTP request time from response-generation time.

These conventions are intended for local development diagnostics. Production observability should use structured, access-controlled logs and appropriate retention. Do not log authentication credentials, access/refresh tokens, or unnecessary sensitive healthcare data. If raw question text is logged during development, protect the terminal output and captured log files accordingly.

## Conversation context manager status (16 December 2026)

The initial backend implementation now supports doctor-availability and pharmacy-hours task continuation, partial entity updates, task switching, reset detection, task timestamps/expiration, and doctor-entity provenance. Manual testing confirmed doctor date follow-ups, pharmacy weekday follow-ups, doctor-to-pharmacy switching, and switching back to doctor availability. The developer reported 9 passing context-switching tests and 2 passing pharmacy-service tests. Broader task coverage and lifecycle behavior remain in progress. See [Conversation Context Manager Next Phase](../CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md) for the design, boundaries, examples, and acceptance tests.
