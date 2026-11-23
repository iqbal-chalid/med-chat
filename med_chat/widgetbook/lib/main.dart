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
