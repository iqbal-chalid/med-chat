import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';

import '../../../../core/network/device_ip_address_service.dart';

import '../../../../core/storage/preferences_service.dart';
import '../../../../core/theme/app_colors.dart';

class LoginPage extends StatefulWidget {
  const LoginPage({
    required this.preferencesService,
    super.key,
    this.onAccountLogin,
    required this.onApiBaseUrlChanged,
  });

  final PreferencesService preferencesService;
  final Future<void> Function(String email, String password)? onAccountLogin;
  final Future<void> Function(String value) onApiBaseUrlChanged;

  @override
  State<LoginPage> createState() => _LoginPageState();
}

class _LoginPageState extends State<LoginPage> {
  final _formKey = GlobalKey<FormState>();

  final _emailController = TextEditingController();
  final _passwordController = TextEditingController();
  late final TextEditingController _apiBaseUrlController;

  late String _languageCode;

  bool _obscurePassword = true;
  bool _isLoading = false;
  bool _isSavingLanguage = false;

  bool get _isIndonesian => _languageCode == 'id';

  String get _defaultApiBaseUrl {
    if (kIsWeb) return 'http://127.0.0.1:8000';
    if (defaultTargetPlatform == TargetPlatform.android) {
      return 'http://192.168.56.1:8000';
    }
    return 'http://127.0.0.1:8000';
  }

  @override
  void initState() {
    super.initState();
    _languageCode = widget.preferencesService.languageCode;
    _apiBaseUrlController = TextEditingController(
      text: widget.preferencesService.developerApiBaseUrl ?? _defaultApiBaseUrl,
    );
  }

  @override
  void dispose() {
    _emailController.dispose();
    _passwordController.dispose();
    _apiBaseUrlController.dispose();
    super.dispose();
  }

  Future<void> _changeLanguage(String? languageCode) async {
    if (languageCode == null || languageCode == _languageCode) return;

    setState(() => _isSavingLanguage = true);

    try {
      await widget.preferencesService.setLanguageCode(languageCode);

      if (!mounted) return;

      setState(() {
        _languageCode = languageCode;
      });
    } catch (_) {
      if (mounted) {
        _showMessage(
          _isIndonesian
              ? 'Gagal menyimpan pilihan bahasa.'
              : 'Failed to save language preference.',
        );
      }
    } finally {
      if (mounted) {
        setState(() => _isSavingLanguage = false);
      }
    }
  }

  Future<void> _login() async {
    if (!_formKey.currentState!.validate()) return;

    if (widget.onAccountLogin == null) {
      _showMessage(
        _isIndonesian
            ? 'Autentikasi belum terhubung.'
            : 'Remote authentication is not connected yet.',
      );
      return;
    }

    final apiBaseUrl = _normalizeBaseUrl(_apiBaseUrlController.text);
    if (apiBaseUrl == null) {
      _showMessage(_isIndonesian
          ? 'Alamat server tidak valid. Contoh: http://192.168.56.1:8000'
          : 'Invalid server address. Example: http://192.168.56.1:8000');
      return;
    }

    setState(() => _isLoading = true);

    try {
      await widget.onApiBaseUrlChanged(apiBaseUrl);
      _apiBaseUrlController.text = apiBaseUrl;
      await widget.onAccountLogin!(
        _emailController.text.trim(),
        _passwordController.text,
      );
    } catch (e) {
      if (mounted) {
        final message = e.toString().replaceFirst('Exception: ', '').trim();
        _showMessage(message.isEmpty
            ? (_isIndonesian ? 'Login gagal. Periksa alamat server dan koneksi.' : 'Login failed. Check the server address and connection.')
            : message);
      }
    } finally {
      if (mounted) setState(() => _isLoading = false);
    }
  }

  String? _normalizeBaseUrl(String value) {
    final raw = value.trim().replaceAll(RegExp(r'/+$'), '');
    final uri = Uri.tryParse(raw);
    if (uri == null || !uri.hasAuthority || uri.host.isEmpty ||
        (uri.scheme != 'http' && uri.scheme != 'https')) {
      return null;
    }
    return raw;
  }

  Future<void> _showServerSettings() async {
    final originalValue = _apiBaseUrlController.text;
    var deviceIpAddresses = getDeviceIpAddresses();
    final selected = await showDialog<String>(
      context: context,
      builder: (dialogContext) => StatefulBuilder(
        builder: (dialogContext, setDialogState) => AlertDialog(
        scrollable: true,
        title: Row(
          children: [
            const Icon(Icons.dns_outlined),
            const SizedBox(width: 10),
            Expanded(child: Text(_isIndonesian ? 'Pengaturan server' : 'Server settings')),
          ],
        ),
        content: SizedBox(
          width: 420,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(_isIndonesian
                  ? 'Pilih alamat server atau masukkan alamat IP dan port secara manual.'
                  : 'Choose a server address or enter an IP address and port manually.'),
              const SizedBox(height: 14),
              Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: Theme.of(dialogContext).colorScheme.surfaceContainerHighest,
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Row(
                      children: [
                        const Icon(Icons.phone_android_outlined, size: 18),
                        const SizedBox(width: 8),
                        Expanded(
                          child: Text(
                            _isIndonesian ? 'IP perangkat ini' : 'This device IP',
                            style: Theme.of(dialogContext).textTheme.titleSmall,
                          ),
                        ),
                        IconButton(
                          tooltip: _isIndonesian ? 'Muat ulang' : 'Refresh',
                          visualDensity: VisualDensity.compact,
                          onPressed: () {
                            setDialogState(() {
                              deviceIpAddresses = getDeviceIpAddresses();
                            });
                          },
                          icon: const Icon(Icons.refresh, size: 18),
                        ),
                      ],
                    ),
                    FutureBuilder<List<String>>(
                      future: deviceIpAddresses,
                      builder: (context, snapshot) {
                        if (snapshot.connectionState == ConnectionState.waiting) {
                          return Text(
                            _isIndonesian ? 'Mendeteksi alamat IP...' : 'Detecting IP address...',
                            style: Theme.of(context).textTheme.bodySmall,
                          );
                        }
                        final addresses = snapshot.data ?? const <String>[];
                        if (addresses.isEmpty) {
                          return Text(
                            _isIndonesian
                                ? 'Alamat IP Wi-Fi tidak tersedia.'
                                : 'No local IP address available.',
                            style: Theme.of(context).textTheme.bodySmall,
                          );
                        }
                        return Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            for (final address in addresses)
                              Padding(
                                padding: const EdgeInsets.only(top: 3),
                                child: SelectableText(
                                  address,
                                  style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                                        fontWeight: FontWeight.w600,
                                      ),
                                ),
                              ),
                          ],
                        );
                      },
                    ),
                    const SizedBox(height: 4),
                    Text(
                      _isIndonesian
                          ? 'Ini adalah IP ponsel, bukan alamat server tujuan.'
                          : 'This is your phone IP, not the target server address.',
                      style: Theme.of(dialogContext).textTheme.bodySmall,
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 16),
              DropdownMenu<String>(
                key: const ValueKey('login-server-address-menu'),
                initialSelection: const [
                  'http://192.168.56.1:8000',
                  'http://10.0.2.2:8000',
                  'http://127.0.0.1:8000',
                  'http://localhost:8000',
                ].contains(originalValue) ? originalValue : null,
                expandedInsets: EdgeInsets.zero,
                enableFilter: true,
                enableSearch: true,
                label: Text(_isIndonesian ? 'Alamat server' : 'Server address'),
                leadingIcon: const Icon(Icons.link),
                onSelected: (value) {
                  if (value != null) _apiBaseUrlController.text = value;
                },
                dropdownMenuEntries: const [
                  DropdownMenuEntry(value: 'http://192.168.56.1:8000', label: '192.168.56.1 — PC host (default)'),
                  DropdownMenuEntry(value: 'http://10.0.2.2:8000', label: '10.0.2.2 — Android emulator'),
                  DropdownMenuEntry(value: 'http://127.0.0.1:8000', label: '127.0.0.1 — Localhost / Web'),
                  DropdownMenuEntry(value: 'http://localhost:8000', label: 'localhost — Localhost'),
                ],
              ),
              const SizedBox(height: 12),
              TextField(
                controller: _apiBaseUrlController,
                keyboardType: TextInputType.url,
                decoration: InputDecoration(
                  labelText: _isIndonesian ? 'Alamat manual' : 'Manual address',
                  hintText: 'http://192.168.1.100:8000',
                  prefixIcon: const Icon(Icons.edit_outlined),
                ),
              ),
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () {
              _apiBaseUrlController.text = originalValue;
              Navigator.of(dialogContext).pop();
            },
            child: Text(_isIndonesian ? 'Batal' : 'Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(dialogContext).pop(_apiBaseUrlController.text),
            child: Text(_isIndonesian ? 'Simpan' : 'Save'),
          ),
        ],
      ),
      ),
    );

    if (selected == null || !mounted) return;
    final normalized = _normalizeBaseUrl(selected);
    if (normalized == null) {
      _showMessage(_isIndonesian
          ? 'Alamat server tidak valid. Contoh: http://192.168.56.1:8000'
          : 'Invalid server address. Example: http://192.168.56.1:8000');
      return;
    }

    try {
      await widget.onApiBaseUrlChanged(normalized);
      _apiBaseUrlController.text = normalized;
      if (mounted) {
        _showMessage(_isIndonesian ? 'Alamat server disimpan.' : 'Server address saved.');
      }
    } catch (error) {
      if (mounted) _showMessage(error.toString());
    }
  }

  Widget _buildServerSettingsButton() {
    return Align(
      alignment: Alignment.centerRight,
      child: IconButton(
        tooltip: _isIndonesian ? 'Pengaturan server' : 'Server settings',
        onPressed: _showServerSettings,
        icon: const Icon(Icons.settings_outlined),
      ),
    );
  }

  void _showMessage(String message) {
    ScaffoldMessenger.of(context)
        .showSnackBar(SnackBar(content: Text(message)));
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(24),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 420),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  _buildServerSettingsButton(),
                  _buildHeader(),
                  const SizedBox(height: 40),
                  _buildLoginForm(),
                  const SizedBox(height: 24),
                  _buildLoginButton(),
                  const SizedBox(height: 24),
                  _buildLanguageSelector(),
                  const SizedBox(height: 20),
                  _buildFooter(),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildHeader() {
    return Column(
      children: [
        Container(
          width: 76,
          height: 76,
          decoration: BoxDecoration(
            color: AppColors.primaryLight,
            borderRadius: BorderRadius.circular(24),
          ),
          child: const Icon(
            Icons.favorite_rounded,
            color: AppColors.primary,
            size: 42,
          ),
        ),
        const SizedBox(height: 20),
        const Text(
          'MedChat',
          style: TextStyle(
            fontSize: 30,
            fontWeight: FontWeight.bold,
            color: AppColors.textPrimary,
          ),
        ),
        const SizedBox(height: 8),
        Text(
          _isIndonesian
              ? 'Asisten percakapan layanan kesehatan Anda'
              : 'Your healthcare conversation companion',
          textAlign: TextAlign.center,
          style: const TextStyle(fontSize: 14, color: AppColors.textSecondary),
        ),
      ],
    );
  }

  Widget _buildLoginForm() {
    return Form(
      key: _formKey,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            _isIndonesian ? 'Selamat datang di MedChat' : 'Welcome to MedChat',
            style: const TextStyle(
              fontSize: 22,
              fontWeight: FontWeight.w600,
              color: AppColors.textPrimary,
            ),
          ),
          const SizedBox(height: 8),
          Text(
            _isIndonesian ? 'Masuk untuk melanjutkan.' : 'Sign in to continue.',
            style: const TextStyle(color: AppColors.textSecondary),
          ),
          const SizedBox(height: 28),
          _buildTextField(
            controller: _emailController,
            label: _isIndonesian ? 'Alamat email' : 'Email address',
            icon: Icons.email_outlined,
            keyboardType: TextInputType.emailAddress,
            validator: (value) {
              if (value == null || value.trim().isEmpty) {
                return _isIndonesian
                    ? 'Masukkan alamat email Anda'
                    : 'Please enter your email';
              }

              if (!value.contains('@')) {
                return _isIndonesian
                    ? 'Masukkan alamat email yang valid'
                    : 'Please enter a valid email';
              }

              return null;
            },
          ),
          const SizedBox(height: 16),
          _buildTextField(
            controller: _passwordController,
            label: _isIndonesian ? 'Kata sandi' : 'Password',
            icon: Icons.lock_outline,
            obscureText: _obscurePassword,
            suffixIcon: IconButton(
              onPressed: () {
                setState(() {
                  _obscurePassword = !_obscurePassword;
                });
              },
              icon: Icon(
                _obscurePassword
                    ? Icons.visibility_outlined
                    : Icons.visibility_off_outlined,
                color: AppColors.textSecondary,
              ),
            ),
            validator: (value) {
              if (value == null || value.isEmpty) {
                return _isIndonesian
                    ? 'Masukkan kata sandi Anda'
                    : 'Please enter your password';
              }

              return null;
            },
          ),
        ],
      ),
    );
  }

  Widget _buildTextField({
    required TextEditingController controller,
    required String label,
    required IconData icon,
    TextInputType? keyboardType,
    bool obscureText = false,
    Widget? suffixIcon,
    String? Function(String?)? validator,
  }) {
    return TextFormField(
      controller: controller,
      keyboardType: keyboardType,
      obscureText: obscureText,
      validator: validator,
      decoration: InputDecoration(
        labelText: label,
        prefixIcon: Icon(icon, color: AppColors.textSecondary),
        suffixIcon: suffixIcon,
      ),
    );
  }

  Widget _buildLoginButton() {
    return SizedBox(
      height: 52,
      child: ElevatedButton(
        onPressed: _isLoading ? null : _login,
        child: _isLoading
            ? const SizedBox(
                width: 22,
                height: 22,
                child: CircularProgressIndicator(
                  strokeWidth: 2,
                  color: Colors.white,
                ),
              )
            : Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Text(
                    _isIndonesian ? 'Masuk' : 'Sign In',
                    style: const TextStyle(
                      fontSize: 15,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                  const SizedBox(width: 8),
                  const Icon(Icons.arrow_forward_rounded, size: 18),
                ],
              ),
      ),
    );
  }

  Widget _buildLanguageSelector() {
    return Center(
      child: Wrap(
        alignment: WrapAlignment.center,
        crossAxisAlignment: WrapCrossAlignment.center,
        spacing: 8,
        runSpacing: 4,
        children: [
          Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(
                Icons.language_rounded,
                size: 20,
                color: AppColors.textSecondary,
              ),
              const SizedBox(width: 8),
              Text(
                _isIndonesian ? 'Bahasa' : 'Language',
                style: const TextStyle(
                  fontSize: 14,
                  color: AppColors.textSecondary,
                ),
              ),
            ],
          ),
          DropdownButton<String>(
            value: _languageCode,
            underline: const SizedBox.shrink(),
            borderRadius: BorderRadius.circular(12),
            onChanged: _isSavingLanguage ? null : _changeLanguage,
            items: const [
              DropdownMenuItem(value: 'id', child: Text('🇮🇩 Indonesia')),
              DropdownMenuItem(value: 'en', child: Text('🇬🇧 English')),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildFooter() {
    return Text(
      _isIndonesian
          ? 'MedChat membantu Anda mendapatkan informasi dan layanan '
                'kesehatan. Aplikasi ini tidak menggantikan saran medis '
                'dari tenaga profesional.'
          : 'MedChat helps you explore healthcare information '
                'and services. It does not replace professional medical advice.',
      textAlign: TextAlign.center,
      style: const TextStyle(
        fontSize: 12,
        height: 1.5,
        color: AppColors.textSecondary,
      ),
    );
  }
}
