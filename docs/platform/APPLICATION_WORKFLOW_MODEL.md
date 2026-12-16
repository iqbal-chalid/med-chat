# Application Workflow Model

## Purpose

Define the conceptual model for application interactions that may be simple independent operations or multi-step workflows.

## Core concepts
- **Application:** configured experience and its capabilities.
- **Chat Session:** conversational history and interaction surface.
- **Action:** one application operation.
- **Workflow Definition:** reusable description/implementation of a process.
- **Workflow Instance:** a user's active or historical execution of a workflow definition.
- **Interaction:** user input or choice, submitted in natural language or through GENUI.
- **Activity:** chronological record of meaningful workflow events and changes.

## Ownership and concurrency

A workflow instance belongs to the application user, not to a chat session. There may be only one active instance of a given workflow type per user across all chat sessions. If the user requests the same workflow again, the application should direct them to the existing instance and offer to resume it; it must not silently create a duplicate. Different workflow types may run concurrently.

## Lifecycle

A workflow is active while it is collecting input, waiting for confirmation, processing an Action, waiting for an external operation, or ready for another interaction. Terminal outcomes are completed, cancelled, and failed. A recoverable business-level Action result does not automatically mean the whole workflow has failed. A terminal workflow releases its active-instance exclusivity.

## Flexible progression

A workflow is not required to be a linear wizard. Depending on its rules, the user may revisit prior information, change an earlier answer, skip optional steps, redirect the goal, pause, resume, or cancel. The backend determines valid transitions and remains authoritative over state.

## Cross-session continuity

A user can resume an active workflow from another chat session. Chat history explains what happened; a Workflow Status / My Activities view aggregates where active and historical workflows stand. Starting a workflow automatically makes it discoverable in that status view. In the current Flutter navigation, **Ongoing** is the user-facing label reserved for this future activity-center responsibility; its Active and History tabs are currently placeholders without workflow data integration.

## Presentation and events

Workflow updates communicate current state. Activity events preserve the chronological history of meaningful changes. A workflow may use conversational interaction, GENUI components, or a combination. Confirmation requirements are determined by backend policy.

## Guiding distinction

**Chat tells the story of what happened. Status tells the user where things stand.**


See also: [Flutter Client Guide](../med_chat/README.md), [Workflow Engine Specification](WORKFLOW_ENGINE_SPECIFICATION.md), and [Platform Specifications Index](README.md).

## Conversation context manager status (16 December 2026)

The initial backend implementation now supports doctor-availability and pharmacy-hours task continuation, partial entity updates, task switching, reset detection, task timestamps/expiration, and doctor-entity provenance. Manual testing confirmed doctor date follow-ups, pharmacy weekday follow-ups, doctor-to-pharmacy switching, and switching back to doctor availability. The developer reported 9 passing context-switching tests and 2 passing pharmacy-service tests. Broader task coverage and lifecycle behavior remain in progress. See [Conversation Context Manager Next Phase](../CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md) for the design, boundaries, examples, and acceptance tests.
