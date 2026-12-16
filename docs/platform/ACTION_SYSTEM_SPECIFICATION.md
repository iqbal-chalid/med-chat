# Action System Specification

## Purpose

An Action represents one application operation, whether invoked from AI coordination, direct user interaction, a workflow, or an internal process.

## Definition and implementation
- **Action Definition:** stable identifier, purpose/description, parameters, types and constraints, required context, authorization requirements, and confirmation policy.
- **Action Implementation:** registered Python handler that performs the operation.
- **Action Registry:** maps definitions to approved implementations.
- **Action Executor:** controls validation, authorization, confirmation, execution, and result processing.

Definitions and handlers are separate so the application can describe capabilities to AI without exposing executable code.

## Invocation paths
AI may request an Action, but does not execute it. Flutter may submit a deterministic interaction that maps to an Action without invoking AI. Workflows may invoke Actions as part of progression. Internal backend processes may also use the same execution path. All invocation paths must use common controls.

## Backend authority
Django validates parameters, checks permissions and resource ownership, enforces business rules, obtains required user confirmation, executes the handler, and processes the result. AI requests are untrusted and cannot bypass these controls.

## Results
Action results are structured and distinguish successful execution, business-level outcomes, validation failures, authorization failures, and execution errors. A business outcome may be recoverable within a workflow and need not terminate it.

## Relationships
Actions are independent operations; workflows coordinate multiple Actions and state transitions. GENUI presents input or confirmation requirements but is not coupled to a particular Action implementation. The Interaction Protocol carries user-facing results.

## Deferred technical design
Concrete schemas, registry interfaces, validation mechanics, permission models, confirmation lifecycle, idempotency, transaction handling, asynchronous execution, and retry semantics will be defined during implementation.

## Conversation context manager status (16 December 2026)

The initial backend implementation now supports doctor-availability and pharmacy-hours task continuation, partial entity updates, task switching, reset detection, task timestamps/expiration, and doctor-entity provenance. Manual testing confirmed doctor date follow-ups, pharmacy weekday follow-ups, doctor-to-pharmacy switching, and switching back to doctor availability. The developer reported 9 passing context-switching tests and 2 passing pharmacy-service tests. Broader task coverage and lifecycle behavior remain in progress. See [Conversation Context Manager Next Phase](../CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md) for the design, boundaries, examples, and acceptance tests.
