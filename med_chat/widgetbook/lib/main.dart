import 'package:flutter/material.dart';
import 'package:widgetbook/widgetbook.dart';

import 'package:med_chat/core/theme/app_theme.dart';

import 'use_cases/a2ui/text_use_case.dart';
import 'use_cases/a2ui/button_use_case.dart';
import 'use_cases/a2ui/card_use_case.dart';
import 'use_cases/a2ui/doctor_card_use_case.dart';

final medChatLightTheme = WidgetbookTheme(
  name: 'MedChat Light',
  data: AppTheme.light,
);

void main() {
  runApp(const WidgetbookApp());
}

class WidgetbookApp extends StatelessWidget {
  const WidgetbookApp({super.key});

  @override
  Widget build(BuildContext context) {
    return Widgetbook.material(
      directories: [
        WidgetbookFolder(
          name: 'A2UI',
          children: [
            WidgetbookComponent(
              name: 'Text',
              useCases: [
                WidgetbookUseCase(
                  name: 'Default',
                  builder: (_) => const TextUseCase(),
                ),
              ],
            ),
            WidgetbookComponent(
              name: 'Button',
              useCases: [
                WidgetbookUseCase(
                  name: 'Default',
                  builder: (_) => const ButtonUseCase(),
                ),
              ],
            ),
            WidgetbookComponent(
              name: 'Card',
              useCases: [
                WidgetbookUseCase(
                  name: 'Default',
                  builder: (_) => const CardUseCase(),
                ),
              ],
            ),
            WidgetbookComponent(
              name: 'Doctor Card',
              useCases: [
                WidgetbookUseCase(
                  name: 'Default',
                  builder: (_) => const DoctorCardUseCase(),
                ),
              ],
            ),
          ],
        ),
      ],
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
