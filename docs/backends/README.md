# Backend Documentation

This folder contains documentation for backend services in the MedChat repository. Backend source code remains under the repository-level `backends/` directory; documentation is centralized here.

## Documents

- [Backend Architecture](ARCHITECTURE.md) — backend directory convention, service boundaries, account identity, and architectural direction.
- [Django Chat Service](django_chat/README.md) — setup, Account/AuthIdentity, JWT authentication, chat models, API endpoints, verification, and development limitations for `backends/django_chat/`.

## Current Services

| Service source | Documentation | Status |
|---|---|---|
| [`backends/django_chat/`](../../backends/django_chat/) | [Django Chat Service](django_chat/README.md) | Implemented development backend: JWT auth, account-scoped Conversation and Message APIs; Flutter integration manually verified |

Future backend services should receive their own documentation subfolder only when they are actually introduced. Do not create placeholder service documentation for services that do not yet exist.

## Current Backend Scope

The Django service currently provides identity mapping, JWT login/refresh, and authenticated conversation/message endpoints. Automatic assistant response generation is not implemented. The immediate application work is to complete non-AI conversation management in Flutter before choosing an AI provider.
