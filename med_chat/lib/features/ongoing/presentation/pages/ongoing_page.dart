import 'package:flutter/material.dart';

import '../../../../core/theme/app_colors.dart';

class OngoingPage extends StatelessWidget {
  const OngoingPage({super.key});

  @override
  Widget build(BuildContext context) {
    return DefaultTabController(
      length: 2,
      child: Scaffold(
        appBar: AppBar(
          title: const Text('Ongoing'),
          bottom: const TabBar(
            tabs: [
              Tab(text: 'Active'),
              Tab(text: 'History'),
            ],
          ),
        ),
        body: const TabBarView(
          children: [
            _OngoingEmptyState(
              icon: Icons.pending_actions_outlined,
              title: 'Nothing ongoing',
              message:
                  'When you start an action or a multi-step process, '
                  'you can follow it here.',
            ),
            _OngoingEmptyState(
              icon: Icons.history,
              title: 'No history yet',
              message:
                  'Your completed and cancelled activities will appear here.',
            ),
          ],
        ),
      ),
    );
  }
}

class _OngoingEmptyState extends StatelessWidget {
  const _OngoingEmptyState({
    required this.icon,
    required this.title,
    required this.message,
  });

  final IconData icon;
  final String title;
  final String message;

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(32),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(icon, size: 48, color: AppColors.textDisabled),
            const SizedBox(height: 16),
            Text(title, style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 8),
            Text(
              message,
              textAlign: TextAlign.center,
              style: Theme.of(context).textTheme.bodyMedium,
            ),
          ],
        ),
      ),
    );
  }
}
