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
