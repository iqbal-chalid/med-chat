# Application Configuration Specification

## Purpose

Application configuration controls the appearance and initial experience of a MedChat application without embedding business-specific configuration in Flutter code.

## Configuration areas
1. **Branding:** application name, logo, app icon, splash-screen assets, welcome/login illustrations, and reusable assets.
2. **Theme:** Material 3 seed colors, light/dark palettes, appearance mode, optional explicit overrides, and predefined presets.
3. **Welcome Experience:** welcome messages, suggested interactions, and introductory presentation.

## Theme model
Material 3 is the default theme system. Administrators should be able to choose seed colors and preview generated palettes rather than manually edit JSON. Light and dark themes may have independent seeds and overrides. Appearance modes include System, Light, and Dark. Explicit token overrides take precedence over generated values. Presets may include Modern Purple (`#6750A4`), Ocean Blue (`#0061A4`), and Fresh Teal (`#006A60`).

Standard components inherit the application theme. Custom components are expected to respect supported theme tokens. User appearance preference may be stored according to application policy.

## Branding and splash behavior
Administrators manage branding assets and published configuration. Native launch screens are platform-specific and may require a new app build for some elements. Flutter can display a configurable splash experience after Flutter starts, using published backend assets/settings.

## Lifecycle and delivery
Configuration supports draft and published states, preview, and versioning. Flutter retrieves published configuration, caches it locally, and refreshes when online. Cached configuration supports offline continuity but is not authoritative. Django remains the source of published configuration. Configuration is separate from runtime workflow state.


## Current implementation checkpoint (9 December 2026)

The first backend configuration slice is implemented in Django `apps.configuration`:

- `AppSetting` stores global application settings.
- `LocalizedContent` stores language-specific content.
- `GET /api/configuration/?language={languageCode}` returns the selected language, a `settings` collection, and a `content` collection.
- The initial `welcome_message` content is seeded for Indonesian (`id`) and English (`en`).
- The endpoint is public and read-only. Sensitive values must not be stored in either model.

The Flutter client reads the locally persisted language preference and requests the matching welcome content. The welcome is displayed as a transient assistant message in a new/empty chat; it is not a persisted conversation message and is not sent to the AI responder. Existing conversations with messages do not receive it again. A configuration request failure is non-fatal and the chat continues without the welcome.

This implementation covers localized welcome content only. The broader lifecycle described above—draft/published configuration, preview, versioning, theme and branding delivery, offline cache, and refresh/synchronization policy—remains a target design, not an implemented feature.

## Conversation context manager status (16 December 2026)

The initial backend implementation now supports doctor-availability and pharmacy-hours task continuation, partial entity updates, task switching, reset detection, task timestamps/expiration, and doctor-entity provenance. Manual testing confirmed doctor date follow-ups, pharmacy weekday follow-ups, doctor-to-pharmacy switching, and switching back to doctor availability. The developer reported 9 passing context-switching tests and 2 passing pharmacy-service tests. Broader task coverage and lifecycle behavior remain in progress. See [Conversation Context Manager Next Phase](../CONVERSATION_CONTEXT_MANAGER_NEXT_PHASE.md) for the design, boundaries, examples, and acceptance tests.
