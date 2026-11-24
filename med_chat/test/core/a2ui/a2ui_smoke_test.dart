import 'package:a2ui_core/a2ui_core.dart';
import 'package:a2ui_flutter/a2ui_flutter.dart';
import 'package:a2ui_flutter/basic_catalog.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

class A2uiTestApp extends StatefulWidget {
  const A2uiTestApp({super.key});

  @override
  State<A2uiTestApp> createState() => _A2uiTestAppState();
}

class _A2uiTestAppState extends State<A2uiTestApp> {
  final processor = MessageProcessor<ComponentImplementation>(
    catalogs: [basicCatalog()],
  );

  SurfaceModel<ComponentImplementation>? surface;
  String lastAction = 'No action';

  @override
  void initState() {
    super.initState();

    processor.model.onSurfaceCreated.subscribe((created) {
      setState(() => surface = created);
    });

    processor.model.onAction.subscribe((action) {
      setState(() => lastAction = action.name);
    });

    processor.processMessages([
      {
        'version': '1.0',
        'createSurface': {
          'surfaceId': 'hello',
          'catalogId': BasicCatalog.v1_0Id,
        },
      },
      {
        'version': '1.0',
        'updateComponents': {
          'surfaceId': 'hello',
          'components': [
            {
              'id': 'root',
              'component': 'Column',
              'children': ['greeting', 'button'],
            },
            {'id': 'greeting', 'component': 'Text', 'text': 'Hello, MedChat!'},
            {
              'id': 'button',
              'component': 'Button',
              'child': 'button_label',
              'action': {
                'event': {'name': 'test_action'},
              },
            },
            {
              'id': 'button_label',
              'component': 'Text',
              'text': 'Test interaction',
            },
          ],
        },
      },
    ]);
  }

  @override
  void dispose() {
    processor.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      home: Scaffold(
        body: surface == null
            ? const SizedBox.shrink()
            : Column(
                children: [
                  Expanded(child: A2uiSurface(surface: surface!)),
                  Text(lastAction),
                ],
              ),
      ),
    );
  }
}

void main() {
  testWidgets('A2UI renders a surface and handles button actions', (
    tester,
  ) async {
    await tester.pumpWidget(const A2uiTestApp());

    await tester.pumpAndSettle();

    // Verify A2UI rendering.
    expect(find.text('Hello, MedChat!'), findsOneWidget);
    expect(find.text('Test interaction'), findsOneWidget);

    // Verify user interaction.
    await tester.tap(find.text('Test interaction'));
    await tester.pumpAndSettle();

    expect(find.text('test_action'), findsOneWidget);
  });
}
