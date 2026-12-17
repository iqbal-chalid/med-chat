import '../catalog/genui_catalog.dart';

/// Validates the server's declarative GENUI definition against the local
/// allowlist before the feature renders any component.
class GenUiProcessor {
  Map<String, Map<String, dynamic>> process(Map<String, dynamic> definition) {
    final version = definition['protocol_version'];
    if (version != '1.0') {
      throw FormatException('Unsupported GENUI protocol version: $version');
    }

    final rawComponents = definition['components'];
    if (rawComponents is! List) {
      throw const FormatException('GENUI definition must contain a components list.');
    }

    final result = <String, Map<String, dynamic>>{};
    for (final raw in rawComponents) {
      if (raw is! Map) continue;
      final component = Map<String, dynamic>.from(raw);
      final id = component['id'];
      final type = component['type'];
      if (id is! String || id.isEmpty || type is! String) continue;
      if (!GenUiCatalog.supports(type)) continue;

      final rawProps = component['props'];
      final props = rawProps is Map
          ? Map<String, dynamic>.from(rawProps)
          : <String, dynamic>{};
      result[id] = {'id': id, 'type': type, 'props': props};
    }
    return result;
  }
}
