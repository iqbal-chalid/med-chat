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

A user can resume an active workflow from another chat session. Chat history explains what happened; a Workflow Status / My Activities view aggregates where active and historical workflows stand. Starting a workflow automatically makes it discoverable in that status view. In the current Flutter navigation, **Ongoing** is the user-facing activity center. Its first data integration is the local appointment feed; general workflow-instance aggregation remains future work.

## Presentation and events

Workflow updates communicate current state. Activity events preserve the chronological history of meaningful changes. A workflow may use conversational interaction, GENUI components, or a combination. Confirmation requirements are determined by backend policy.

## Guiding distinction

**Chat tells the story of what happened. Status tells the user where things stand.**


See also: [Flutter Client Guide](../med_chat/README.md), [Workflow Engine Specification](WORKFLOW_ENGINE_SPECIFICATION.md), and [Platform Specifications Index](README.md).

## Current implementation boundary (17 December 2026)

A backend `ConversationContextManager` now supports limited doctor-availability and pharmacy-hours follow-up context, entity updates, task switching, reset detection, and expiration. Doctor availability also supports calendar-week and calendar-month searches. This implementation does not constitute the general Action/Workflow engine specified by this document. Facility discovery remains a separate planned capability. See [Conversation Coordination and NLU](../backends/django_chat/CONVERSATION_COORDINATION.md) for implemented behavior and gaps.

## Appointment booking implementation update

The first GENUI-backed workflow is doctor appointment booking. A confirmed appointment is persisted on the server and cached locally in Drift. Ongoing now aggregates locally cached appointments: confirmed appointments remain Active until their scheduled end time, while completed, cancelled, no-show, and time-expired appointments appear in History. Expiry is a client-side presentation state and does not silently mutate the authoritative Django appointment status. The reusable Workflow Instance and Activity models remain future work; this initial implementation uses the appointment record as the activity source.
