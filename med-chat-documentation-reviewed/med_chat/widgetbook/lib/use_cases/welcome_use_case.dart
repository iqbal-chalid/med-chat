import 'package:flutter/material.dart';
import 'package:widgetbook_annotation/widgetbook_annotation.dart' as widgetbook;

@widgetbook.UseCase(name: 'Default', type: Text)
Widget buildWelcomeUseCase(BuildContext context) {
  return const Center(
    child: Text(
      'Welcome to MedChat Widgetbook!',
      style: TextStyle(fontSize: 24),
    ),
  );
}
