import 'package:flutter/material.dart';
import 'package:shadcn_flutter/shadcn_flutter.dart' as shadcn;

import '../../../../core/theme/app_colors.dart';

class UiPlaygroundPage extends StatefulWidget {
  const UiPlaygroundPage({super.key});

  @override
  State<UiPlaygroundPage> createState() => _UiPlaygroundPageState();
}

class _UiPlaygroundPageState extends State<UiPlaygroundPage> {
  final TextEditingController _textController = TextEditingController();

  String _submittedText = '';

  @override
  void dispose() {
    _textController.dispose();
    super.dispose();
  }

  void _submitText() {
    setState(() {
      _submittedText = _textController.text;
    });
  }

  @override
  Widget build(BuildContext context) {
    return shadcn.ShadcnLayer(
      theme: const shadcn.ThemeData(
        colorScheme: shadcn.ColorSchemes.lightZinc,
        radius: 0.5,
      ),
      child: Scaffold(
        backgroundColor: AppColors.background,
        appBar: AppBar(
          title: const Text('UI Playground'),
          actions: [
            IconButton(
              onPressed: () {
                _textController.clear();
                setState(() {
                  _submittedText = '';
                });
              },
              icon: const Icon(Icons.refresh),
              tooltip: 'Reset',
            ),
          ],
        ),
        body: SingleChildScrollView(
          padding: const EdgeInsets.all(20),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              _buildIntroduction(),
              const SizedBox(height: 32),

              _buildSectionTitle('Buttons'),
              _buildButtons(),
              const SizedBox(height: 32),

              _buildSectionTitle('Cards'),
              _buildCards(),
              const SizedBox(height: 32),

              _buildSectionTitle('Avatar'),
              _buildAvatars(),
              const SizedBox(height: 32),

              _buildSectionTitle('Badges'),
              _buildBadges(),
              const SizedBox(height: 32),

              _buildSectionTitle('Text Field'),
              _buildTextField(),
              const SizedBox(height: 32),

              _buildSectionTitle('Text Field Result'),
              _buildTextResult(),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildIntroduction() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text(
          'Component Playground',
          style: TextStyle(
            fontSize: 24,
            fontWeight: FontWeight.bold,
            color: AppColors.textPrimary,
          ),
        ),
        const SizedBox(height: 8),
        const Text(
          'Experiment with shadcn_flutter components '
          'for the MedChat design system.',
          style: TextStyle(fontSize: 14, color: AppColors.textSecondary),
        ),
      ],
    );
  }

  Widget _buildSectionTitle(String title) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 16),
      child: Text(
        title,
        style: const TextStyle(
          fontSize: 18,
          fontWeight: FontWeight.w600,
          color: AppColors.textPrimary,
        ),
      ),
    );
  }

  Widget _buildButtons() {
    return Wrap(
      spacing: 12,
      runSpacing: 12,
      children: [
        shadcn.Button.primary(onPressed: () {}, child: const Text('Primary')),
        shadcn.Button.secondary(
          onPressed: () {},
          child: const Text('Secondary'),
        ),
        shadcn.Button.outline(onPressed: () {}, child: const Text('Outline')),
        shadcn.Button.ghost(onPressed: () {}, child: const Text('Ghost')),
        shadcn.Button.destructive(
          onPressed: () {},
          child: const Text('Destructive'),
        ),
      ],
    );
  }

  Widget _buildCards() {
    return Column(
      children: [
        shadcn.Card(
          padding: const EdgeInsets.all(16),
          child: Row(
            children: [
              const Icon(
                Icons.medical_services_outlined,
                size: 32,
                color: AppColors.primary,
              ),
              const SizedBox(width: 16),
              const Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Healthcare Services',
                      style: TextStyle(
                        fontWeight: FontWeight.w600,
                        fontSize: 16,
                      ),
                    ),
                    SizedBox(height: 4),
                    Text(
                      'Find doctors and medical services.',
                      style: TextStyle(
                        color: AppColors.textSecondary,
                        fontSize: 13,
                      ),
                    ),
                  ],
                ),
              ),
              const Icon(Icons.chevron_right),
            ],
          ),
        ),
        const SizedBox(height: 12),
        shadcn.Card(
          filled: true,
          fillColor: AppColors.primaryLight,
          padding: const EdgeInsets.all(16),
          child: const Row(
            children: [
              Icon(Icons.favorite_outline, color: AppColors.primaryDark),
              SizedBox(width: 12),
              Expanded(
                child: Text(
                  'Your health journey starts here.',
                  style: TextStyle(
                    color: AppColors.primaryDark,
                    fontWeight: FontWeight.w500,
                  ),
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _buildAvatars() {
    return const Row(
      children: [
        shadcn.Avatar(initials: 'JD', size: 44),
        SizedBox(width: 16),
        shadcn.Avatar(
          initials: 'MC',
          size: 52,
          backgroundColor: AppColors.primaryLight,
        ),
        SizedBox(width: 16),
        shadcn.Avatar(
          initials: 'DR',
          size: 64,
          backgroundColor: AppColors.primary,
        ),
      ],
    );
  }

  Widget _buildBadges() {
    return Wrap(
      spacing: 12,
      runSpacing: 12,
      children: const [
        shadcn.PrimaryBadge(child: Text('Primary')),
        shadcn.SecondaryBadge(child: Text('Secondary')),
        shadcn.OutlineBadge(child: Text('Outline')),
        shadcn.DestructiveBadge(child: Text('Destructive')),
      ],
    );
  }

  Widget _buildTextField() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        shadcn.TextField(
          controller: _textController,
          hintText: 'Type something here...',
          onSubmitted: (_) => _submitText(),
        ),
        const SizedBox(height: 12),
        shadcn.Button.primary(
          onPressed: _submitText,
          child: const Text('Submit'),
        ),
      ],
    );
  }

  Widget _buildTextResult() {
    return shadcn.Card(
      padding: const EdgeInsets.all(16),
      child: SizedBox(
        width: double.infinity,
        child: Text(
          _submittedText.isEmpty
              ? 'Your submitted text will appear here.'
              : _submittedText,
          style: const TextStyle(color: AppColors.textPrimary, fontSize: 14),
        ),
      ),
    );
  }
}
