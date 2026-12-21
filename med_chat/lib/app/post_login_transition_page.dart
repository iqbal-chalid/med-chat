import 'dart:async';

import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../core/widgets/medchat_brand.dart';

/// A brief branded transition shown only after a successful interactive login.
class PostLoginTransitionPage extends StatefulWidget {
  const PostLoginTransitionPage({super.key});

  @override
  State<PostLoginTransitionPage> createState() => _PostLoginTransitionPageState();
}

class _PostLoginTransitionPageState extends State<PostLoginTransitionPage> {
  Timer? _navigationTimer;

  @override
  void initState() {
    super.initState();
    _navigationTimer = Timer(const Duration(milliseconds: 1100), () {
      if (mounted) context.go('/chat');
    });
  }

  @override
  void dispose() {
    _navigationTimer?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Theme.of(context).colorScheme.surface,
      body: Center(
        child: Padding(
          padding: const EdgeInsets.all(32),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const MedChatBrand(
                markSize: 92,
                wordmarkFontSize: 30,
                spacing: 16,
                tagline: 'Your healthcare conversation companion',
              ),
              const SizedBox(height: 28),
              const SizedBox(width: 24, height: 24, child: CircularProgressIndicator(strokeWidth: 2)),
            ],
          ),
        ),
      ),
    );
  }
}
