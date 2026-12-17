# Extensibility and Plugin Architecture — Draft

> Status: draft for future review; not part of the approved specification set.

## Purpose

Allow MedChat to add capabilities without coupling the generic platform core to individual business domains or integrations.

## Principles
- Keep the platform core generic and stable.
- Prefer extension through explicit registration and stable contracts.
- Keep backend and Flutter implementation details behind their respective boundaries.
- Validate compatibility and permissions before an extension is available.
- Do not execute arbitrary code received from the server.

## Extension categories
Potential extension points include Action handlers, workflow implementations, GENUI component registrations, external service adapters, and application configuration capabilities.

## Backend extensions
Backend extensions may register Action definitions and Python handlers, workflow definitions and implementations, and external-service adapters. Registration should be explicit and discoverable. Extension code remains trusted server-side code and is subject to normal validation, authorization, logging, and testing.

## Flutter extensions
Flutter may expand its component catalog through application releases. Components register stable logical type IDs, supported properties, data shapes, events, and compatibility metadata. The backend refers to logical IDs, never Dart class names. A server response cannot install or execute arbitrary Flutter code.

## Compatibility and availability
Extensions may declare versions, dependencies, and supported protocol capabilities. The application should only expose extensions that are installed, enabled, and compatible with the current client/backend. Unsupported extensions require safe fallback behavior.

## Security
Treat extension metadata and all server/model input as untrusted. Enforce authorization at the backend, restrict component properties, validate external-service credentials, and audit consequential operations.

## Future design areas
Dynamic package installation, marketplace/discovery, extension lifecycle management, dependency resolution, signing, sandboxing, and tenant-specific extension policies are not defined. The term plugin should not imply arbitrary runtime code loading.

## Current implementation boundary (17 December 2026)

A backend `ConversationContextManager` now supports limited doctor-availability and pharmacy-hours follow-up context, entity updates, task switching, reset detection, and expiration. Doctor availability also supports calendar-week and calendar-month searches. This implementation does not constitute the general Action/Workflow engine specified by this document. Facility discovery remains a separate planned capability. See [Conversation Coordination and NLU](../backends/django_chat/CONVERSATION_COORDINATION.md) for implemented behavior and gaps.
