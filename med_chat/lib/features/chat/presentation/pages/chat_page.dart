import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../../../core/theme/app_colors.dart';

class ChatPage extends StatelessWidget {
  const ChatPage({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('MedChat')),
      body: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Hello!', style: Theme.of(context).textTheme.headlineMedium),
            const SizedBox(height: 8),
            Text(
              'Your AI Healthcare Assistant',
              style: Theme.of(context).textTheme.bodyMedium,
            ),
            const SizedBox(height: 24),

            ElevatedButton(onPressed: () {}, child: const Text('Get Started')),

            const SizedBox(height: 12),

            // Temporary navigation test
            OutlinedButton.icon(
              onPressed: () {
                context.go('/playground');
              },
              icon: const Icon(Icons.science_outlined),
              label: const Text('Open UI Playground'),
            ),

            const SizedBox(height: 16),

            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: AppColors.primaryLight,
                borderRadius: BorderRadius.circular(12),
              ),
              child: const Text(
                'Your health journey starts here.',
                style: TextStyle(color: AppColors.primaryDark),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
