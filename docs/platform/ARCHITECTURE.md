# MedChat Architecture

## Vision

MedChat is intended to be a generic, server-driven conversational application platform. A reusable Flutter client hosts application experiences across domains. Business-specific behavior is primarily introduced by backend capabilities, workflows, configuration, and declarative UI descriptions rather than by creating a separate Flutter application for every business.

## Responsibility boundaries

### Flutter client
- Acts as a generic runtime and renderer.
- Renders chat messages and registered GENUI components.
- Collects structured user input and sends interaction events.
- Applies published branding and theme configuration.
- Provides local persistence, offline interaction support where practical, and synchronization.
- Does not own business rules or authoritative workflow state.

### Backend application engine
- Owns application state, business rules, validation, authorization, and persistence.
- Defines and executes Actions and Workflows.
- Assembles user-facing responses and GENUI descriptions.
- Controls confirmation requirements and consequential operations.
- Supplies application configuration and relevant AI context.

### AI coordination layer
- Understands natural-language intent, extracts parameters, asks for clarification, and proposes available capabilities or next steps.
- Does not directly execute Python, access the application database, own business rules, or authorize operations.
- Is replaceable; the application contracts must not depend on one model provider.

### GENUI
- Defines a declarative component description and interaction model.
- Resolves interaction requirements into registered component types.
- Does not execute arbitrary code supplied by the server.

## Interaction principle

A user may communicate through natural language or direct component interaction. Deterministic widget events should bypass AI when their meaning is already explicit. The backend validates and processes all authoritative operations. The client renders the resulting response and lets the user inspect, accept, reject, modify, or redirect proposals.

## Workflow principle

Workflows are flexible rather than fixed linear forms. They may branch, revisit earlier inputs, pause, resume in another chat session, or be cancelled. Workflow ownership is per application user, not per chat session.

## Offline principle

Flutter maintains useful local data and durable pending operations. The backend remains authoritative for business state. Offline capability is explicit: some local review and data-entry tasks can continue, while online-only operations wait for connectivity.

## Guiding principle

**AI proposes, the application facilitates, and the user decides.**

## Conversation context manager status (16 December 2026)

The initial backend implementation now supports doctor-availability and pharmacy-hours task continuation, partial entity updates, task switching, reset detection, task timestamps/expiration, and doctor-entity provenance. Manual testing confirmed doctor date follow-ups, pharmacy weekday follow-ups, doctor-to-pharmacy switching, and switching back to doctor availability. The developer reported 9 passing context-switching tests and 2 passing pharmacy-service tests. Broader task coverage and lifecycle behavior remain in progress. See [Conversation Context Manager Next Phase](../CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md) for the design, boundaries, examples, and acceptance tests.
