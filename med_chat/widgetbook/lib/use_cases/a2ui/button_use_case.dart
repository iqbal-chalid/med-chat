import 'package:a2ui_core/a2ui_core.dart';
import 'package:a2ui_flutter/a2ui_flutter.dart';
import 'package:a2ui_flutter/basic_catalog.dart';
import 'package:flutter/material.dart';

class ButtonUseCase extends StatefulWidget {
  const ButtonUseCase({super.key});

  @override
  State<ButtonUseCase> createState() => _ButtonUseCaseState();
}

class _ButtonUseCaseState extends State<ButtonUseCase> {
  late final MessageProcessor<ComponentImplementation> processor;

  SurfaceModel<ComponentImplementation>? surface;

  @override
  void initState() {
    super.initState();

    processor = MessageProcessor<ComponentImplementation>(
      catalogs: [basicCatalog()],
    );

    processor.model.onSurfaceCreated.subscribe((created) {
      if (mounted) {
        setState(() => surface = created);
      }
    });

    processor.model.onAction.subscribe((action) {
      debugPrint('A2UI Action: ${action.name}');
    });

    processor.processMessages([
      {
        'version': '1.0',
        'createSurface': {
          'surfaceId': 'button-demo',
          'catalogId': BasicCatalog.v1_0Id,
        },
      },
      {
        'version': '1.0',
        'updateComponents': {
          'surfaceId': 'button-demo',
          'components': [
            {
              'id': 'root',
              'component': 'Column',
              'children': ['description', 'button'],
            },
            {
              'id': 'description',
              'component': 'Text',
              'text': 'Select an action to continue.',
            },
            {
              'id': 'button',
              'component': 'Button',
              'child': 'buttonLabel',
              'action': {
                'event': {'name': 'select_doctor'},
              },
            },
            {'id': 'buttonLabel', 'component': 'Text', 'text': 'Find a Doctor'},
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
    return Scaffold(
      body: Center(
        child: surface == null
            ? const CircularProgressIndicator()
            : A2uiSurface(surface: surface!),
      ),
    );
  }
}
