# Widgetbook Setup

## 1. Purpose

Widgetbook is a development-time tool for cataloging, previewing, and testing reusable MedChat widgets in isolation. It is separate from the MedChat application and is not part of the runtime user experience.

Widgetbook and GenUI have different responsibilities:

- **Widgetbook** helps developers build and inspect components during development.
- **GenUI** is planned as a runtime mechanism for rendering approved interactive components in response to conversation context.

## 2. Repository layout

Widgetbook lives in its own Flutter project inside the MedChat repository:

```text
med_chat/
├── lib/                  # Main MedChat application
├── pubspec.yaml          # Package name: med_chat
└── widgetbook/
    ├── lib/
    │   ├── main.dart
    │   └── main.directories.g.dart  # Generated; do not edit manually
    └── pubspec.yaml      # Package name: widgetbook_workspace
```

The Widgetbook project depends on the main application through a local path dependency:

```yaml
dependencies:
  med_chat:
    path: ../
```

The dependency key `med_chat` must match the `name` in the main application's `pubspec.yaml`. The path is relative to the Widgetbook project directory.

## 3. Dependencies

The current Widgetbook project uses these packages (version constraints from its `pubspec.yaml`):

```yaml
dependencies:
  widgetbook: ^3.25.0
  widgetbook_annotation: ^3.11.0
  med_chat:
    path: ../

dev_dependencies:
  widgetbook_generator: ^3.24.0
  build_runner: ^2.16.1
```

Keep the generated dependency versions and lockfile in sync when upgrading packages.

## 4. Shared Material theme

Widgetbook imports the existing MedChat theme instead of maintaining a duplicate theme definition:

```dart
import 'package:med_chat/core/theme/app_theme.dart';

final medChatLightTheme = WidgetbookTheme(
  name: 'MedChat Light',
  data: AppTheme.light,
);
```

`AppTheme.light` returns Flutter Material `ThemeData` and uses the app's `AppColors` tokens. The Widgetbook `MaterialThemeAddon` supplies this theme to Material widgets in use cases.

The `AppColors` file does not need to be imported directly by Widgetbook's `main.dart` unless that file itself uses `AppColors`; `app_theme.dart` already imports it.

**Important:** This integration currently covers Flutter Material `ThemeData`. `shadcn_flutter` has its own theme configuration (currently used by the app's UI playground through `ShadcnLayer`). Its Widgetbook integration still needs to be handled when shadcn-based components are added to the catalog.

## 5. Device viewport previews

The `ViewportAddon` provides device-size previews in Widgetbook. Current presets include:

- iPhone 13
- iPhone 13 Mini
- iPhone 13 Pro Max
- Samsung Galaxy Note 20

These presets simulate viewport dimensions and platform characteristics inside Widgetbook. Running Widgetbook in Chrome with these presets does not mean the app is running natively on a physical phone.

## 6. Main entry point

The current `widgetbook/lib/main.dart` follows this pattern:

```dart
import 'package:flutter/material.dart';
import 'package:widgetbook/widgetbook.dart';
import 'package:widgetbook_annotation/widgetbook_annotation.dart' as widgetbook;

import 'package:med_chat/core/theme/app_theme.dart';

import 'main.directories.g.dart';

final medChatLightTheme = WidgetbookTheme(
  name: 'MedChat Light',
  data: AppTheme.light,
);

void main() {
  runApp(const WidgetbookApp());
}

@widgetbook.App()
class WidgetbookApp extends StatelessWidget {
  const WidgetbookApp({super.key});

  @override
  Widget build(BuildContext context) {
    return Widgetbook.material(
      directories: directories,
      addons: [
        ViewportAddon([
          IosViewports.iPhone13,
          IosViewports.iPhone13Mini,
          IosViewports.iPhone13ProMax,
          AndroidViewports.samsungGalaxyNote20,
        ]),
        MaterialThemeAddon(
          themes: [medChatLightTheme],
          initialTheme: medChatLightTheme,
        ),
      ],
    );
  }
}
```

`main.directories.g.dart` is generated from annotated use cases. Regenerate it after adding or changing annotated use cases.

## 7. Common commands

Run these commands from the `widgetbook/` directory:

```bash
flutter pub get
dart run build_runner build -d
flutter analyze
flutter run -d chrome
```

The current Widgetbook setup has been analyzed successfully with no issues.

## 8. Planned next steps

- Create a catalog for reusable MedChat components.
- Add use cases for component variants and states.
- Start with components such as `AppButton`, `AppTextField`, and `AppCard`.
- Preview components across the configured mobile viewports.
- Integrate the shadcn theme configuration into Widgetbook when shadcn-based use cases are introduced.
