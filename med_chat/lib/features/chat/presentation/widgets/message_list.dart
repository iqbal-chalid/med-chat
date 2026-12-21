import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../../models/chat_message.dart';
import '../cubit/chat_state.dart';
import 'message_bubble.dart';

class MessageList extends StatelessWidget {
  const MessageList({
    required this.messages,
    required this.scrollController,
    this.isSending = false,
    this.messageError,
    this.onRetry,
    this.onBookingTap,
    this.onCancelAppointment,
    super.key,
  });

  final List<ChatMessage> messages;
  final ScrollController scrollController;
  final bool isSending;
  final ChatMessageError? messageError;
  final ValueChanged<String>? onRetry;
  final VoidCallback? onBookingTap;
  final ValueChanged<Map<String, dynamic>>? onCancelAppointment;

  List<ChatMessage> _messagesInConversationOrder(List<ChatMessage> source) {
    final users = source.where((message) => message.isUser).toList();
    final assistants = source
        .where((message) => message.sender == MessageSender.assistant)
        .toList();
    final otherMessages = source
        .where(
          (message) =>
              !message.isUser && message.sender != MessageSender.assistant,
        )
        .toList();

    if (users.isEmpty) return source;

    final repliesByUser = <String, List<ChatMessage>>{};
    final unlinkedAssistants = <ChatMessage>[];

    for (final assistant in assistants) {
      final target = assistant.replyTo;
      if (target == null || target.isEmpty) {
        unlinkedAssistants.add(assistant);
      } else {
        repliesByUser.putIfAbsent(target, () => []).add(assistant);
      }
    }

    // Keep the welcome/intro assistant message before the first user message.
    final firstUserTime = users.first.createdAt;
    final prelude = unlinkedAssistants
        .where((message) => !message.createdAt.isAfter(firstUserTime))
        .toList();
    final legacyReplies = unlinkedAssistants
        .where((message) => message.createdAt.isAfter(firstUserTime))
        .toList();

    final ordered = <ChatMessage>[...prelude];
    var legacyReplyIndex = 0;

    for (final user in users) {
      ordered.add(user);
      final stableUserId = user.clientMessageId ?? user.id;
      final linkedReplies = repliesByUser.remove(stableUserId) ?? [];
      ordered.addAll(linkedReplies);

      // Older persisted assistant messages predate reply_to. Keep them
      // readable until the transcript is refreshed with durable associations.
      if (linkedReplies.isEmpty && legacyReplyIndex < legacyReplies.length) {
        ordered.add(legacyReplies[legacyReplyIndex++]);
      }
    }

    for (final remaining in repliesByUser.values) {
      ordered.addAll(remaining);
    }
    if (legacyReplyIndex < legacyReplies.length) {
      ordered.addAll(legacyReplies.skip(legacyReplyIndex));
    }
    ordered.addAll(otherMessages);
    return ordered;
  }

  @override
  Widget build(BuildContext context) {
    final children = <Widget>[];
    DateTime? previousDate;

    // Prefer persisted replyTo relationships. Legacy messages without a
    // relationship retain a FIFO fallback until their transcript is refreshed.
    final displayMessages = _messagesInConversationOrder(messages);

    for (var messageIndex = 0; messageIndex < displayMessages.length; messageIndex++) {
      final message = displayMessages[messageIndex];
      final previousMessage = messageIndex > 0
          ? displayMessages[messageIndex - 1]
          : null;
      final showAssistantAvatar =
          message.sender == MessageSender.assistant &&
          previousMessage?.sender != MessageSender.assistant;
      final localDate = message.createdAt.toLocal();

      if (previousDate == null ||
          !DateUtils.isSameDay(previousDate, localDate)) {
        children.add(_DateSeparator(date: localDate));
        children.add(const SizedBox(height: 12));
      }

      children.add(
        Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            MessageBubble(
              message: message,
              onBookingTap: onBookingTap,
              onCancelAppointment: onCancelAppointment,
              showAssistantAvatar: showAssistantAvatar,
            ),
            if (messageError != null &&
                message.id == messageError!.messageId) ...[
              const SizedBox(height: 8),
              _MessageErrorPanel(error: messageError!, onRetry: onRetry),
            ],
          ],
        ),
      );

      children.add(const SizedBox(height: 16));

      previousDate = localDate;
    }

    if (isSending) {
      children.add(const _TypingIndicator());
    }

    return ListView(
      controller: scrollController,
      padding: const EdgeInsets.all(16),
      children: children,
    );
  }
}

// --------------------------------------------------
// Date separator
// --------------------------------------------------

class _DateSeparator extends StatelessWidget {
  const _DateSeparator({required this.date});

  final DateTime date;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    const weekdays = ['Sen', 'Sel', 'Rab', 'Kam', 'Jum', 'Sab', 'Min'];
    const months = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des'];
    final formattedDate = '${weekdays[date.weekday - 1]}, ${date.day} ${months[date.month - 1]}';

    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 8),
      child: Row(
        children: [
          Expanded(
            child: Divider(
              color: theme.colorScheme.outlineVariant,
              thickness: 1,
            ),
          ),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 12),
            child: Text(
              formattedDate,
              style: theme.textTheme.bodySmall?.copyWith(
                color: theme.colorScheme.onSurfaceVariant,
                fontWeight: FontWeight.w500,
              ),
            ),
          ),
          Expanded(
            child: Divider(
              color: theme.colorScheme.outlineVariant,
              thickness: 1,
            ),
          ),
        ],
      ),
    );
  }
}

// --------------------------------------------------
// Message error panel
// --------------------------------------------------

class _MessageErrorPanel extends StatefulWidget {
  const _MessageErrorPanel({required this.error, this.onRetry});

  final ChatMessageError error;
  final ValueChanged<String>? onRetry;

  @override
  State<_MessageErrorPanel> createState() => _MessageErrorPanelState();
}

class _MessageErrorPanelState extends State<_MessageErrorPanel> {
  bool _showDetails = false;

  @override
  Widget build(BuildContext context) {
    const errorColor = Color(0xFFC62828);
    const backgroundColor = Color(0xFFFFF1F0);

    return Align(
      alignment: Alignment.centerRight,
      child: FractionallySizedBox(
        widthFactor: 0.8,
        child: Container(
          padding: const EdgeInsets.all(12),
          decoration: BoxDecoration(
            color: backgroundColor,
            border: Border.all(color: errorColor.withValues(alpha: 0.25)),
            borderRadius: BorderRadius.circular(12),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Icon(Icons.error_outline, size: 18, color: errorColor),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Text(
                      widget.error.message,
                      style: const TextStyle(
                        color: errorColor,
                        fontSize: 13,
                        fontWeight: FontWeight.w500,
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 8),
              if (widget.onRetry != null)
                TextButton.icon(
                  onPressed: () => widget.onRetry!(widget.error.messageId),
                  icon: const Icon(Icons.refresh, size: 16),
                  label: const Text('Retry'),
                  style: TextButton.styleFrom(
                    foregroundColor: errorColor,
                    padding: EdgeInsets.zero,
                    minimumSize: const Size(0, 32),
                    tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                  ),
                ),
              InkWell(
                onTap: () {
                  setState(() {
                    _showDetails = !_showDetails;
                  });
                },
                borderRadius: BorderRadius.circular(4),
                child: Padding(
                  padding: const EdgeInsets.symmetric(vertical: 4),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Text(
                        _showDetails
                            ? 'Hide technical details'
                            : 'Show technical details',
                        style: const TextStyle(
                          color: errorColor,
                          fontSize: 12,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                      const SizedBox(width: 4),
                      Icon(
                        _showDetails
                            ? Icons.keyboard_arrow_up
                            : Icons.keyboard_arrow_down,
                        size: 18,
                        color: errorColor,
                      ),
                    ],
                  ),
                ),
              ),
              if (_showDetails) ...[
                const SizedBox(height: 8),
                const Divider(height: 1, color: Color(0x33C62828)),
                const SizedBox(height: 8),
                SelectableText(
                  widget.error.details,
                  style: const TextStyle(
                    color: errorColor,
                    fontSize: 11,
                    height: 1.4,
                  ),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}

// --------------------------------------------------
// Animated typing indicator
// --------------------------------------------------

class _TypingIndicator extends StatefulWidget {
  const _TypingIndicator();

  @override
  State<_TypingIndicator> createState() => _TypingIndicatorState();
}

class _TypingIndicatorState extends State<_TypingIndicator>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller;

  @override
  void initState() {
    super.initState();

    _controller = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 900),
    )..repeat();
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Align(
      alignment: Alignment.centerLeft,
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 16),
        decoration: BoxDecoration(
          color: theme.colorScheme.surfaceContainerHighest,
          borderRadius: BorderRadius.circular(16),
        ),
        child: AnimatedBuilder(
          animation: _controller,
          builder: (context, child) {
            return Row(
              mainAxisSize: MainAxisSize.min,
              children: List.generate(3, (index) {
                final phase = (_controller.value - index * 0.22) % 1.0;

                final jumpProgress = phase < 0.35
                    ? math.sin(math.pi * phase / 0.35)
                    : 0.0;

                return Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 3),
                  child: Transform.translate(
                    offset: Offset(0, -5.0 * jumpProgress),
                    child: Container(
                      width: 5,
                      height: 5,
                      decoration: BoxDecoration(
                        color: theme.colorScheme.primary,
                        shape: BoxShape.circle,
                      ),
                    ),
                  ),
                );
              }),
            );
          },
        ),
      ),
    );
  }
}
