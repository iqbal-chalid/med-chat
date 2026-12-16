# Interaction Protocol

## Purpose

The Interaction Protocol is the provider-neutral communication contract between Flutter and the backend application. It is independent of business domain, AI provider, and specific backend framework.

## Responsibilities
- The backend decides what user-facing information and interaction are required.
- Flutter displays messages and components, collects user input, and submits structured interaction results.
- AI internal reasoning, hidden prompts, and internal Action requests are not part of the client-facing protocol.

## Supported interaction content
A response may contain one or more user-facing elements, including conversational messages, GENUI descriptions, Action results, workflow updates, activity events, and requests for user input or confirmation. A response may combine a short message with a component in the same turn.

## State and history
The backend owns conversation history and authoritative workflow state. Chat and Workflow Status views refer to the same backend state. Workflow updates communicate current state; activity events preserve chronological changes. Existing history should not be silently rewritten to reflect later state.

## GENUI relationship
GENUI is part of the Interaction Protocol. The protocol transports component descriptions and structured interaction results; GENUI defines the component-description and event semantics.

## Compatibility
The client must handle unsupported component types or protocol versions gracefully. Protocol versioning and client capability negotiation are required design areas. Concrete transport, endpoint paths, and JSON schemas are deferred.

## Offline behavior
The protocol must support pending local input and later synchronization where appropriate. A locally queued interaction must not be represented as backend-acknowledged until the server confirms it.

## Conversation context manager status (16 December 2026)

The initial backend implementation now supports doctor-availability and pharmacy-hours task continuation, partial entity updates, task switching, reset detection, task timestamps/expiration, and doctor-entity provenance. Manual testing confirmed doctor date follow-ups, pharmacy weekday follow-ups, doctor-to-pharmacy switching, and switching back to doctor availability. The developer reported 9 passing context-switching tests and 2 passing pharmacy-service tests. Broader task coverage and lifecycle behavior remain in progress. See [Conversation Context Manager Next Phase](../CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md) for the design, boundaries, examples, and acceptance tests.
