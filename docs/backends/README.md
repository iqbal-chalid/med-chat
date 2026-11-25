# Backend Documentation

This folder contains documentation for the backend services in the MedChat repository. Backend source code remains under the repository-level `backends/` directory; documentation is centralized here under `docs/backends/`.

## Documents

- [Backend Architecture](ARCHITECTURE.md) — backend directory convention, service boundaries, and architectural direction.
- [Django Chat Service](django_chat/README.md) — setup, models, API endpoints, verification, and current limitations for `backends/django_chat/`.

## Current Services

| Service source | Documentation | Status |
|---|---|---|
| [`backends/django_chat/`](../../backends/django_chat/) | [Django Chat Service](django_chat/README.md) | Implemented foundation; Conversation and Message CRUD manually tested |

Future backend services should receive their own documentation subfolder when they are actually introduced. Do not create placeholder service documentation for services that do not yet exist.
