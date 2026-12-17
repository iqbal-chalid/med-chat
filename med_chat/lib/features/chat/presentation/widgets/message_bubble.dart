import 'package:flutter/material.dart';
import 'package:flutter_markdown/flutter_markdown.dart';

import '../../../../core/theme/app_colors.dart';
import '../../models/chat_message.dart';

class MessageBubble extends StatelessWidget {
  const MessageBubble({required this.message, super.key});

  final ChatMessage message;

  @override
  Widget build(BuildContext context) {
    final isUser = message.isUser;
    final theme = Theme.of(context);
    final localDateTime = message.createdAt.toLocal();
    final formattedDate = MaterialLocalizations.of(context).formatMediumDate(localDateTime);
    final formattedTime = TimeOfDay.fromDateTime(localDateTime).format(context);
    final textColor = isUser ? Colors.white : AppColors.textPrimary;

    final markdownStyle = MarkdownStyleSheet.fromTheme(theme).copyWith(
      p: theme.textTheme.bodyMedium?.copyWith(color: textColor, height: 1.45),
      h1: theme.textTheme.headlineSmall?.copyWith(color: textColor, fontWeight: FontWeight.w700),
      h2: theme.textTheme.titleLarge?.copyWith(color: textColor, fontWeight: FontWeight.w700),
      h3: theme.textTheme.titleMedium?.copyWith(color: textColor, fontWeight: FontWeight.w600),
      h4: theme.textTheme.titleSmall?.copyWith(color: textColor, fontWeight: FontWeight.w600),
      h5: theme.textTheme.bodyLarge?.copyWith(color: textColor, fontWeight: FontWeight.w600),
      h6: theme.textTheme.bodyMedium?.copyWith(color: textColor, fontWeight: FontWeight.w600),
      listBullet: theme.textTheme.bodyMedium?.copyWith(color: textColor),
      blockquote: theme.textTheme.bodyMedium?.copyWith(
        color: isUser ? Colors.white70 : AppColors.textSecondary,
        fontStyle: FontStyle.italic,
      ),
      code: theme.textTheme.bodySmall?.copyWith(
        color: textColor,
        fontFamily: 'monospace',
        backgroundColor: isUser ? Colors.white.withValues(alpha: 0.16) : theme.colorScheme.surfaceContainerHighest,
      ),
      a: theme.textTheme.bodyMedium?.copyWith(
        color: isUser ? Colors.white : theme.colorScheme.primary,
        decoration: TextDecoration.underline,
      ),
    );

    return Align(
      alignment: isUser ? Alignment.centerRight : Alignment.centerLeft,
      child: ConstrainedBox(
        constraints: BoxConstraints(maxWidth: MediaQuery.sizeOf(context).width * 0.80),
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
          decoration: BoxDecoration(
            color: isUser ? AppColors.primary : AppColors.surfaceSecondary,
            borderRadius: BorderRadius.only(
              topLeft: const Radius.circular(16),
              topRight: const Radius.circular(16),
              bottomLeft: Radius.circular(isUser ? 16 : 4),
              bottomRight: Radius.circular(isUser ? 4 : 16),
            ),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              Align(
                alignment: Alignment.centerLeft,
                child: MarkdownBody(
                  data: message.content,
                  selectable: true,
                  styleSheet: markdownStyle,
                ),
              ),
              const SizedBox(height: 6),
              Text(
                '$formattedDate · $formattedTime',
                style: theme.textTheme.bodySmall?.copyWith(
                  color: isUser ? Colors.white70 : AppColors.textSecondary,
                  fontSize: 10,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
