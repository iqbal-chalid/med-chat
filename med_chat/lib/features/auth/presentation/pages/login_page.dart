import 'package:flutter/material.dart';

import '../../../../core/storage/preferences_service.dart';
import '../../../../core/theme/app_colors.dart';

class LoginPage extends StatefulWidget {
  const LoginPage({
    required this.preferencesService,
    super.key,
    this.onAccountLogin,
  });

  final PreferencesService preferencesService;
  final Future<void> Function(String email, String password)? onAccountLogin;

  @override
  State<LoginPage> createState() => _LoginPageState();
}

class _LoginPageState extends State<LoginPage> {
  final _formKey = GlobalKey<FormState>();

  final _emailController = TextEditingController();
  final _passwordController = TextEditingController();

  late String _languageCode;

  bool _obscurePassword = true;
  bool _isLoading = false;
  bool _isSavingLanguage = false;

  bool get _isIndonesian => _languageCode == 'id';

  @override
  void initState() {
    super.initState();
    _languageCode = widget.preferencesService.languageCode;
  }

  @override
  void dispose() {
    _emailController.dispose();
    _passwordController.dispose();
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

    setState(() => _isLoading = true);

    try {
      await widget.onAccountLogin!(
        _emailController.text.trim(),
        _passwordController.text,
      );
    } catch (e) {
      if (mounted) {
        _showMessage(
          _isIndonesian
              ? 'Login gagal. Silakan coba lagi.'
              : 'Login failed. Please try again.',
        );
      }
    } finally {
      if (mounted) {
        setState(() => _isLoading = false);
      }
    }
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
