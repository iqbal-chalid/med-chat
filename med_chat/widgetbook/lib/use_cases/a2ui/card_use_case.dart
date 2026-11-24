import 'package:a2ui_core/a2ui_core.dart';
import 'package:a2ui_flutter/a2ui_flutter.dart';
import 'package:a2ui_flutter/basic_catalog.dart';
import 'package:flutter/material.dart';

class CardUseCase extends StatefulWidget {
  const CardUseCase({super.key});

  @override
  State<CardUseCase> createState() => _CardUseCaseState();
}

class _CardUseCaseState extends State<CardUseCase> {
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
          'surfaceId': 'card-demo',
          'catalogId': BasicCatalog.v1_0Id,
        },
      },
      {
        'version': '1.0',
        'updateComponents': {
          'surfaceId': 'card-demo',
          'components': [
            {
              'id': 'root',
              'component': 'Column',
              'children': ['card'],
            },
            {'id': 'card', 'component': 'Card', 'child': 'cardContent'},
            {
              'id': 'cardContent',
              'component': 'Column',
              'children': ['title', 'description'],
            },
            {'id': 'title', 'component': 'Text', 'text': 'Health Consultation'},
            {
              'id': 'description',
              'component': 'Text',
              'text': 'Get guidance from a healthcare professional.',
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
    return Scaffold(
      body: Center(
        child: surface == null
            ? const CircularProgressIndicator()
            : Padding(
                padding: const EdgeInsets.all(16),
                child: A2uiSurface(surface: surface!),
              ),
      ),
    );
  }
}
