# AI Coordination Model

## Role

AI provides conversation capability: it understands the user's message in the context supplied by the application and may request an application Action when needed. It is a coordinator, not the business engine.

## Responsibilities
- Interpret natural-language intent.
- Extract candidate parameters and identify missing information.
- Ask concise clarification questions.
- Understand relevant conversation and workflow context supplied by the backend.
- Select or propose an available Action or workflow transition.
- Produce a conversational response when no Action is needed.

## Backend responsibilities
The Django application supplies instructions, application knowledge, available Action definitions, and runtime context. It validates AI output, resolves requested capabilities, enforces authorization and confirmation, invokes Python handlers, updates authoritative state, and creates user-facing responses and GENUI descriptions.

AI must not directly access application databases, execute Django code, or bypass backend validation. The model's output is untrusted input.

## Context categories
1. **AI Instructions:** role, purpose, language/style, behavioral rules, restrictions, and confirmation guidance.
2. **Application Knowledge:** descriptive information about app capabilities. Dynamic records should be retrieved through Actions rather than embedded as stale prompt text.
3. **Available Actions:** identifiers, descriptions, parameter definitions, types, constraints, and confirmation metadata.
4. **Runtime Context:** user and session identity, conversation history, active workflow, collected values, relevant application state, and previous Action results.

## Action definition and implementation
An Action definition describes what the model may request. A separately registered Python handler implements the operation. The model requests an Action; Django decides whether and how it may run.

## Interaction outcomes
AI may return a conversational answer, request clarification, or propose an Action/transition. The backend determines the appropriate user-facing message, interaction request, GENUI component, workflow update, and activity event. Flutter does not receive hidden model reasoning or internal tool requests.

## Confirmation and safety
The backend owns confirmation policy. AI cannot waive confirmation. Provider output is validated as untrusted data, and all Action paths—including direct UI interactions—use the same authorization and execution controls.

## Provider independence
The contract is model- and provider-neutral. Gemma is an initial implementation choice, not a permanent architectural dependency.

**AI understands and coordinates. Django Chat decides and executes. GENUI determines the presentation. Flutter renders it.**

## Current implementation mapping (3 December 2026)

The current Django chat implementation introduces a deterministic NLU pass before the AI responder:

1. `NLUEngine` normalizes the latest user message, applies rule-based intent detection, and extracts entities for supported intents.
2. `ConversationCoordinator` handles recognized greetings, selected date/time questions, and a subset of doctor-availability requests without model inference.
3. The coordinator invokes the configured responder factory only when no current deterministic branch handles the message.
4. Doctor availability remains a Django domain-service operation; the Healthcare service is authoritative for doctors and schedule intervals.

This is a first implementation of the coordination principle, not the complete future Action/Workflow orchestration described above. The current NLU is rule-based and has known coverage gaps. Some intents declared by the model are not yet emitted by the rule detector or handled as dedicated coordinator branches. See the [Conversation Coordination and NLU implementation guide](../backends/django_chat/CONVERSATION_COORDINATION.md) for the concrete behavior and benchmark results.
## NLU-first routing checkpoint (8 December 2026)

The current NLU engine applies rule-based detection first and invokes the supervised ML classifier only when the rules return `UNKNOWN`. The ML pipeline uses TF-IDF and Logistic Regression and emits one of five labels: `GREETING`, `DATE_TIME`, `FIND_AVAILABLE_DOCTORS`, `AI_REQUIRED`, or `OUT_OF_CONTEXT`. The runtime enum and coordinator must recognize the same labels. The deterministic intents should return directly; only the AI-required/fallback path should construct the responder and invoke Gemma.

The latest fixed evaluation set contains 50 examples (10 per intent) and was reported as 50/50 correct, with 293 training examples. This score is limited to that evaluation set. Continue testing new utterances and keep evaluation examples separate from training data.

## Conversation context manager status (16 December 2026)

The initial backend implementation now supports doctor-availability and pharmacy-hours task continuation, partial entity updates, task switching, reset detection, task timestamps/expiration, and doctor-entity provenance. Manual testing confirmed doctor date follow-ups, pharmacy weekday follow-ups, doctor-to-pharmacy switching, and switching back to doctor availability. The developer reported 9 passing context-switching tests and 2 passing pharmacy-service tests. Broader task coverage and lifecycle behavior remain in progress. See [Conversation Context Manager Next Phase](../CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md) for the design, boundaries, examples, and acceptance tests.
