import 'package:a2ui_core/a2ui_core.dart';
import 'package:a2ui_flutter/a2ui_flutter.dart';
import 'package:a2ui_flutter/basic_catalog.dart';
import 'package:flutter/material.dart';

class TextUseCase extends StatefulWidget {
  const TextUseCase({super.key});

  @override
  State<TextUseCase> createState() => _TextUseCaseState();
}

class _TextUseCaseState extends State<TextUseCase> {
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

    processor.processMessages([
      {
        'version': '1.0',
        'createSurface': {
          'surfaceId': 'text-demo',
          'catalogId': BasicCatalog.v1_0Id,
        },
      },
      {
        'version': '1.0',
        'updateComponents': {
          'surfaceId': 'text-demo',
          'components': [
            {
              'id': 'root',
              'component': 'Column',
              'children': ['greeting'],
            },
            {
              'id': 'greeting',
              'component': 'Text',
              'text': 'Welcome to MedChatx!',
            },
          ],
        },
      },
    ]);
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
