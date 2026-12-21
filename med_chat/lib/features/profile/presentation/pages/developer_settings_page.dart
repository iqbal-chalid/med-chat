import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

import '../../../../core/config/app_config.dart';
import '../../../../core/network/api_client.dart';
import '../../../../core/storage/preferences_service.dart';
import '../../../../core/storage/app_strings.dart';

class DeveloperSettingsPage extends StatefulWidget {
  const DeveloperSettingsPage({super.key});

  @override
  State<DeveloperSettingsPage> createState() => _DeveloperSettingsPageState();
}

class _DeveloperSettingsPageState extends State<DeveloperSettingsPage> {
  late final TextEditingController _controller;
  bool _testing = false;
  String? _result;
  bool? _connectionSucceeded;

  @override
  void initState() {
    super.initState();
    final preferences = context.read<PreferencesService>();
    _controller = TextEditingController(
      text: preferences.developerApiBaseUrl ?? AppConfig.defaultApiBaseUrl,
    );
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  void _setPreset(String url) {
    setState(() {
      _controller.text = url;
      _result = null;
      _connectionSucceeded = null;
    });
  }

  Future<bool> _save() async {
    final value = _controller.text.trim().replaceFirst(RegExp(r'/+$'), '');
    final uri = Uri.tryParse(value);
    if (uri == null || !{'http', 'https'}.contains(uri.scheme) || uri.host.isEmpty) {
      setState(() {
        _result = 'Enter a valid HTTP or HTTPS URL.';
        _connectionSucceeded = false;
      });
      return false;
    }

    final preferences = context.read<PreferencesService>();
    final apiClient = context.read<ApiClient>();
    await preferences.setDeveloperApiBaseUrl(value);
    if (!mounted) return false;

    apiClient.dio.options.baseUrl = value;
    setState(() {
      _controller.text = value;
      _result = 'Backend URL saved.';
      _connectionSucceeded = true;
    });
    return true;
  }

  Future<void> _test() async {
    final saved = await _save();
    if (!saved || !mounted) return;

    final apiClient = context.read<ApiClient>();
    setState(() {
      _testing = true;
      _result = 'Checking backend connection…';
      _connectionSucceeded = null;
    });

    try {
      final response = await apiClient.dio.get('/').timeout(const Duration(seconds: 8));
      if (!mounted) return;
      setState(() {
        _result = 'Server responded (HTTP ${response.statusCode}).';
        _connectionSucceeded = true;
      });
    } on DioException catch (error) {
      if (!mounted) return;
      final reachable = error.response != null;
      setState(() {
        _result = reachable
            ? 'Server is reachable (HTTP ${error.response?.statusCode}).'
            : 'Connection failed: ${error.message ?? 'Unable to reach server.'}';
        _connectionSucceeded = reachable;
      });
    } catch (error) {
      if (!mounted) return;
      setState(() {
        _result = 'Connection failed: $error';
        _connectionSucceeded = false;
      });
    } finally {
      if (mounted) setState(() => _testing = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Scaffold(
      appBar: AppBar(title: Text(context.tr('developer_settings'))),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(20, 20, 20, 64),
        children: [
          _sectionCard(
            context,
            children: [
              Row(
                children: [
                  Icon(Icons.developer_mode, color: theme.colorScheme.primary),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Text(context.tr('development_environment'), style: theme.textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700)),
                  ),
                  const _InfoBadge(label: 'DEBUG'),
                ],
              ),
              const SizedBox(height: 14),
              const Text(
                'Developer settings are available only in Flutter debug builds. Release builds cannot enable developer mode.',
                style: TextStyle(height: 1.5),
              ),
            ],
          ),
          const SizedBox(height: 20),
          _sectionHeading(context, context.tr('backend_configuration'), 'Set the API server used by this app.'),
          const SizedBox(height: 14),
          TextField(
            controller: _controller,
            keyboardType: TextInputType.url,
            autocorrect: false,
            enableSuggestions: false,
            decoration: InputDecoration(
              labelText: context.tr('backend_url'),
              hintText: 'http://10.0.2.2:8000',
              prefixIcon: Icon(Icons.link),
              border: OutlineInputBorder(),
            ),
          ),
          const SizedBox(height: 22),
          Text('Quick URL presets', style: theme.textTheme.titleSmall?.copyWith(fontWeight: FontWeight.w700)),
          const SizedBox(height: 10),
          _PresetButton(
            icon: Icons.computer_outlined,
            title: 'Localhost',
            subtitle: 'For web and desktop development',
            onPressed: () => _setPreset('http://127.0.0.1:8000'),
          ),
          const SizedBox(height: 10),
          _PresetButton(
            icon: Icons.phone_android_outlined,
            title: 'Android Emulator',
            subtitle: 'Uses the emulator host address',
            onPressed: () => _setPreset('http://10.0.2.2:8000'),
          ),
          const SizedBox(height: 10),
          _PresetButton(
            icon: Icons.wifi_outlined,
            title: 'LAN example',
            subtitle: 'Replace the example IP with your computer IP',
            onPressed: () => _setPreset('http://192.168.1.10:8000'),
          ),
          const SizedBox(height: 24),
          FilledButton.icon(
            onPressed: _testing ? null : _save,
            icon: const Icon(Icons.save_outlined),
            label: Text(context.tr('save_backend_url')),
            style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(52)),
          ),
          const SizedBox(height: 12),
          OutlinedButton.icon(
            onPressed: _testing ? null : _test,
            icon: _testing
                ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2))
                : const Icon(Icons.wifi_tethering),
            label: Text(_testing ? (context.tr('test_connection') + '…') : context.tr('test_connection')),
            style: OutlinedButton.styleFrom(minimumSize: const Size.fromHeight(52)),
          ),
          if (_result != null) ...[
            const SizedBox(height: 14),
            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: _connectionSucceeded == false
                    ? theme.colorScheme.errorContainer
                    : theme.colorScheme.secondaryContainer,
                borderRadius: BorderRadius.circular(12),
              ),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Icon(
                    _connectionSucceeded == false ? Icons.error_outline : Icons.info_outline,
                    size: 20,
                  ),
                  const SizedBox(width: 10),
                  Expanded(child: Text(_result!, style: const TextStyle(height: 1.4))),
                ],
              ),
            ),
          ],
          const SizedBox(height: 28),
          _sectionCard(
            context,
            children: [
              Text(context.tr('build_information'), style: theme.textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700)),
              const SizedBox(height: 14),
              const _InfoRow(label: 'Environment', value: 'development'),
              const SizedBox(height: 10),
              const _InfoRow(label: 'Build mode', value: 'debug'),
              const SizedBox(height: 16),
              const Text(
                'Build-time defaults can be configured with:',
                style: TextStyle(height: 1.5),
              ),
              const SizedBox(height: 8),
              const SelectableText(
                '--dart-define=APP_ENV=development\n--dart-define=API_BASE_URL=http://your-server:8000',
                style: TextStyle(fontFamily: 'monospace', fontSize: 12, height: 1.6),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _sectionHeading(BuildContext context, String title, String subtitle) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(title, style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700)),
        const SizedBox(height: 5),
        Text(subtitle, style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: Theme.of(context).colorScheme.onSurfaceVariant)),
      ],
    );
  }

  Widget _sectionCard(BuildContext context, {required List<Widget> children}) {
    return Container(
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(
        color: Theme.of(context).colorScheme.surfaceContainerLow,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: Theme.of(context).colorScheme.outlineVariant),
      ),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: children),
    );
  }
}

class _PresetButton extends StatelessWidget {
  const _PresetButton({required this.icon, required this.title, required this.subtitle, required this.onPressed});

  final IconData icon;
  final String title;
  final String subtitle;
  final VoidCallback onPressed;

  @override
  Widget build(BuildContext context) {
    return OutlinedButton(
      onPressed: onPressed,
      style: OutlinedButton.styleFrom(
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 14),
        alignment: Alignment.centerLeft,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
      ),
      child: Row(
        children: [
          Icon(icon, size: 22),
          const SizedBox(width: 14),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(title, style: const TextStyle(fontWeight: FontWeight.w600)),
                const SizedBox(height: 3),
                Text(subtitle, style: Theme.of(context).textTheme.bodySmall),
              ],
            ),
          ),
          const Icon(Icons.chevron_right),
        ],
      ),
    );
  }
}

class _InfoBadge extends StatelessWidget {
  const _InfoBadge({required this.label});
  final String label;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 5),
      decoration: BoxDecoration(color: Theme.of(context).colorScheme.primaryContainer, borderRadius: BorderRadius.circular(20)),
      child: Text(label, style: TextStyle(fontSize: 10, fontWeight: FontWeight.bold, color: Theme.of(context).colorScheme.onPrimaryContainer)),
    );
  }
}

class _InfoRow extends StatelessWidget {
  const _InfoRow({required this.label, required this.value});
  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Expanded(child: Text(label, style: TextStyle(color: Theme.of(context).colorScheme.onSurfaceVariant))),
        Text(value, style: const TextStyle(fontWeight: FontWeight.w600)),
      ],
    );
  }
}
