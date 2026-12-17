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

## Current implementation boundary (17 December 2026)

A backend `ConversationContextManager` now supports limited doctor-availability and pharmacy-hours follow-up context, entity updates, task switching, reset detection, and expiration. Doctor availability also supports calendar-week and calendar-month searches. This implementation does not constitute the general Action/Workflow engine specified by this document. Facility discovery remains a separate planned capability. See [Conversation Coordination and NLU](../backends/django_chat/CONVERSATION_COORDINATION.md) for implemented behavior and gaps.
