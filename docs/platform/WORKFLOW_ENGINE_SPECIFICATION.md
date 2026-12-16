# Workflow Engine Specification

## Purpose

The Workflow Engine manages reusable workflow definitions and user-specific workflow instances. It provides consistent lifecycle, event processing, and state ownership across chat sessions.

## Implementation model
Workflow behavior is implemented through Python classes. Each workflow type follows a common base interface/contract. The engine manages instances and lifecycle; a registry maps workflow definitions to their implementations.

## Event-driven execution
Meaningful changes enter as workflow events, such as user input, Action results, confirmation, or cancellation. The engine processes events against the current instance state. Django validates events and controls state transitions.

## Definition and instance
A Workflow Definition describes a reusable workflow type. A Workflow Instance represents one user's execution, including current state and collected information. Instances belong to the application user, not a chat session.

## Concurrency and duplicate requests
Only one active instance of a given workflow type may exist per user across sessions. A duplicate request redirects the user to the existing instance and offers resume. Different workflow types may run concurrently.

## Flexible progression
Workflows need not be fixed linear wizards. They may branch, revisit prior inputs, skip permitted steps, redirect, pause, resume, and cancel. Valid transitions are determined by backend logic.

## Lifecycle
Active states include waiting for input/confirmation, processing an Action, waiting for an external operation, and ready for the next interaction. Terminal outcomes are completed, cancelled, or failed. Recoverable Action outcomes do not automatically fail the workflow.

## Visibility and continuity
Workflow Status / My Activities aggregates active and historical instances and registers an instance when it starts. Chat sessions can resume an existing workflow. Workflow updates expose current state; activity events preserve chronological history.

## Related systems
The engine invokes Actions, requests GENUI interactions, receives events through the Interaction Protocol, and may use AI to interpret natural-language input. AI does not own workflow state or execute transitions independently.

## Conversation context manager status (16 December 2026)

The initial backend implementation now supports doctor-availability and pharmacy-hours task continuation, partial entity updates, task switching, reset detection, task timestamps/expiration, and doctor-entity provenance. Manual testing confirmed doctor date follow-ups, pharmacy weekday follow-ups, doctor-to-pharmacy switching, and switching back to doctor availability. The developer reported 9 passing context-switching tests and 2 passing pharmacy-service tests. Broader task coverage and lifecycle behavior remain in progress. See [Conversation Context Manager Next Phase](../CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md) for the design, boundaries, examples, and acceptance tests.
