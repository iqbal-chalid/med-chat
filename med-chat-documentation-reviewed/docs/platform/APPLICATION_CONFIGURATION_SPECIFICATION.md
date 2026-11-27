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
