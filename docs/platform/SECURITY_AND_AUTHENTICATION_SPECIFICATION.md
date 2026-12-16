# Security and Authentication Specification

## Principles
Security is enforced by the backend, uses stable application identity, follows least privilege, and treats all client/model input as untrusted. Authentication, authorization, and business validation are separate concerns.

## Application identity
MedChat maintains its own stable application user identity. Authentication-provider identities are separate and are mapped to the MedChat user. Chat sessions, workflows, permissions, and user-owned resources use the MedChat application ID—not a provider-specific UID.

## Provider replaceability
The architecture should allow future authentication providers such as Django authentication, Firebase Authentication, Supabase Auth, or OAuth2/OIDC without changing application ownership and business logic. Provider-specific credential/token handling stays behind an integration boundary. The backend validates provider credentials, resolves the external identity, maps it to the MedChat user, and establishes the application context.

The initial implementation uses one selected authentication mechanism. Multiple providers, account linking, and migration infrastructure are future work. If introduced, linking/migration must preserve application data and avoid duplicate accounts. **Design for replaceability. Implement incrementally.**

## Authentication and sessions
The backend is responsible for registration/login/logout, token validation, expiry, refresh policy, and session lifecycle. The client stores credentials using platform-appropriate secure storage and handles expired sessions safely. Multi-device behavior and account lifecycle require explicit policy.

## Authorization
The backend checks roles, permissions, resource ownership, and application context for every protected operation. Client-side visibility is not authorization. Application configuration does not grant access.

## Actions and AI
AI-initiated and direct user Actions use the same authorization, validation, confirmation, and execution controls. AI cannot access the database or execute arbitrary code. Provider output is untrusted. Consequential operations require backend-defined confirmation.

## Transport and input
Use HTTPS/TLS in production, authenticate API requests, validate all inputs, apply appropriate rate limits, and avoid leaking secrets or sensitive data in errors/logs.

## Offline security
Protect cached data and credentials, maintain user separation, define logout cleanup behavior, and do not treat stale offline permissions as authoritative for online operations.

**Identity identifies the user. Authentication verifies the user. Authorization determines what the user may do. The backend enforces all three.**

## Conversation context manager status (16 December 2026)

The initial backend implementation now supports doctor-availability and pharmacy-hours task continuation, partial entity updates, task switching, reset detection, task timestamps/expiration, and doctor-entity provenance. Manual testing confirmed doctor date follow-ups, pharmacy weekday follow-ups, doctor-to-pharmacy switching, and switching back to doctor availability. The developer reported 9 passing context-switching tests and 2 passing pharmacy-service tests. Broader task coverage and lifecycle behavior remain in progress. See [Conversation Context Manager Next Phase](../CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md) for the design, boundaries, examples, and acceptance tests.
