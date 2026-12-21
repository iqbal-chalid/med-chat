import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_markdown/flutter_markdown.dart';

import '../../../../core/theme/app_colors.dart';
import '../../../../core/speech/text_to_speech_service.dart';
import '../../models/chat_message.dart';

class MessageBubble extends StatelessWidget {
  const MessageBubble({
    required this.message,
    this.onBookingTap,
    this.onCancelAppointment,
    this.showAssistantAvatar = false,
    super.key,
  });

  static const bookingButtonMarker = '[[MEDCHAT_BOOKING_BUTTON]]';

  final ChatMessage message;
  final VoidCallback? onBookingTap;
  final ValueChanged<Map<String, dynamic>>? onCancelAppointment;
  final bool showAssistantAvatar;

  @override
  Widget build(BuildContext context) {
    final isUser = message.isUser;
    final theme = Theme.of(context);
    final localDateTime = message.createdAt.toLocal();
    const months = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des'];
    final formattedDate = '${localDateTime.day} ${months[localDateTime.month - 1]}';
    final formattedTime = '${localDateTime.hour.toString().padLeft(2, '0')}.${localDateTime.minute.toString().padLeft(2, '0')}';
    final textColor = isUser ? Colors.white : AppColors.textPrimary;
    final showsBookingButton =
        !isUser && message.content.contains(bookingButtonMarker);
    final appointmentCard = _readMarkerPayload(
      message.content,
      '[[MEDCHAT_APPOINTMENT_CARD:',
    );
    final cancelOptions = _readMarkerPayload(
      message.content,
      '[[MEDCHAT_CANCEL_OPTIONS:',
    );
    var displayContent = message.content
        .replaceAll(bookingButtonMarker, '')
        .trim();
    displayContent = _removeJsonMarker(displayContent, '[[MEDCHAT_APPOINTMENT_CARD:');
    displayContent = _removeJsonMarker(displayContent, '[[MEDCHAT_CANCEL_OPTIONS:');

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

    final bubble = ConstrainedBox(
      constraints: BoxConstraints(
        maxWidth: MediaQuery.sizeOf(context).width *
            (showAssistantAvatar ? 0.72 : 0.80),
      ),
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
                  data: displayContent,
                  selectable: true,
                  styleSheet: markdownStyle,
                  imageBuilder: (uri, title, alt) {
                    if (uri.scheme == 'medchat-avatar') {
                      return Container(
                        width: 36,
                        height: 36,
                        decoration: BoxDecoration(
                          shape: BoxShape.circle,
                          color: theme.colorScheme.primaryContainer,
                        ),
                        alignment: Alignment.center,
                        child: Icon(
                          Icons.person_outline,
                          size: 21,
                          color: theme.colorScheme.onPrimaryContainer,
                        ),
                      );
                    }
                    return ClipOval(
                      child: Image.network(
                        uri.toString(),
                        width: 36,
                        height: 36,
                        fit: BoxFit.cover,
                        errorBuilder: (context, error, stackTrace) => Container(
                          width: 36,
                          height: 36,
                          color: theme.colorScheme.primaryContainer,
                          alignment: Alignment.center,
                          child: Icon(
                            Icons.person_outline,
                            size: 21,
                            color: theme.colorScheme.onPrimaryContainer,
                          ),
                        ),
                      ),
                    );
                  },
                ),
              ),
              if (appointmentCard != null) ...[
                const SizedBox(height: 10),
                _AppointmentConversationCard(
                  appointment: Map<String, dynamic>.from(appointmentCard['appointment'] as Map),
                  event: appointmentCard['event']?.toString() ?? 'BOOKED',
                ),
              ],
              if (cancelOptions != null) ...[
                const SizedBox(height: 10),
                _CancellationOptions(
                  appointments: (cancelOptions as List)
                      .map((item) => Map<String, dynamic>.from(item as Map))
                      .toList(),
                  onCancel: onCancelAppointment,
                ),
              ],
              if (showsBookingButton && onBookingTap != null) ...[
                const SizedBox(height: 12),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    OutlinedButton.icon(
                      onPressed: onBookingTap,
                      icon: const Icon(Icons.calendar_month_outlined),
                      label: const Text('Booking'),
                      style: OutlinedButton.styleFrom(
                        foregroundColor: theme.colorScheme.primary,
                        side: BorderSide(color: theme.colorScheme.primary),
                        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                      ),
                    ),
                  ],
                ),
              ],
              const SizedBox(height: 6),
              Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  if (!isUser && displayContent.isNotEmpty)
                    AnimatedBuilder(
                      animation: TextToSpeechService.instance,
                      builder: (context, child) {
                        final speech = TextToSpeechService.instance;
                        return IconButton(
                          visualDensity: VisualDensity.compact,
                          padding: EdgeInsets.zero,
                          constraints: const BoxConstraints(minWidth: 30, minHeight: 30),
                          tooltip: speech.isSpeaking ? 'Stop reading' : 'Read response aloud',
                          onPressed: () async {
                            if (speech.isSpeaking) {
                              await speech.stop();
                            } else {
                              try {
                                await speech.speak(
                                  displayContent,
                                  localeId: _speechLocaleFor(displayContent),
                                );
                              } catch (error) {
                                if (context.mounted) {
                                  ScaffoldMessenger.of(context).showSnackBar(
                                    SnackBar(
                                      content: Text('Text-to-speech failed: $error'),
                                    ),
                                  );
                                }
                              }
                            }
                          },
                          icon: Icon(
                            speech.isSpeaking ? Icons.stop_circle_outlined : Icons.volume_up_outlined,
                            size: 17,
                          ),
                        );
                      },
                    ),
                  Text(
                    '$formattedDate · $formattedTime',
                    style: theme.textTheme.bodySmall?.copyWith(
                      color: isUser ? Colors.white70 : AppColors.textSecondary,
                      fontSize: 10,
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
      );

    if (isUser) {
      return Align(alignment: Alignment.centerRight, child: bubble);
    }

    return Align(
      alignment: Alignment.centerLeft,
      child: Row(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (showAssistantAvatar) ...[
            Padding(
              padding: const EdgeInsets.only(top: 5, right: 8),
              child: Image.asset(
                'assets/branding/medchat_mark.png',
                width: 28,
                height: 26,
                fit: BoxFit.contain,
                semanticLabel: 'MedChat assistant',
              ),
            ),
          ],
          Flexible(child: bubble),
        ],
      ),
    );
  }
}


dynamic _readMarkerPayload(String content, String marker) {
  final start = content.indexOf(marker);
  if (start < 0) return null;
  final jsonStart = start + marker.length;
  final end = content.indexOf(']]', jsonStart);
  if (end < 0) return null;
  try {
    final decoded = jsonDecode(content.substring(jsonStart, end));
    return decoded;
  } catch (_) {
    return null;
  }
}

String _removeJsonMarker(String content, String marker) {
  final start = content.indexOf(marker);
  if (start < 0) return content;
  final end = content.indexOf(']]', start + marker.length);
  if (end < 0) return content;
  return '${content.substring(0, start)}${content.substring(end + 2)}'.trim();
}

class _AppointmentConversationCard extends StatelessWidget {
  const _AppointmentConversationCard({required this.appointment, required this.event});

  final Map<String, dynamic> appointment;
  final String event;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final date = DateTime.tryParse(appointment['appointment_date']?.toString() ?? '');
    final start = appointment['start_time']?.toString() ?? '';
    final end = appointment['end_time']?.toString() ?? '';
    final cancelled = event == 'CANCELLED';
    final address = appointment['facility_address']?.toString() ?? '';
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: theme.colorScheme.surface,
        border: Border.all(color: theme.colorScheme.outlineVariant),
        borderRadius: BorderRadius.circular(14),
      ),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          CircleAvatar(
            radius: 18,
            backgroundColor: theme.colorScheme.primaryContainer,
            child: Icon(Icons.medical_services_outlined, color: theme.colorScheme.onPrimaryContainer, size: 19),
          ),
          const SizedBox(width: 10),
          Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(appointment['doctor_name']?.toString() ?? 'Doctor', style: theme.textTheme.titleSmall?.copyWith(fontWeight: FontWeight.w700)),
            Text(appointment['specialty_name']?.toString() ?? '', style: theme.textTheme.bodySmall),
            Text(appointment['facility_name']?.toString() ?? '', style: theme.textTheme.bodySmall),
          ])),
          const SizedBox(width: 6),
          _StatusChip(label: cancelled ? 'Cancelled' : 'Confirmed', cancelled: cancelled),
        ]),
        const Divider(height: 22),
        Wrap(spacing: 14, runSpacing: 6, children: [
          _InfoLine(icon: Icons.calendar_today_outlined, text: date == null ? appointment['appointment_date']?.toString() ?? '' : '${date.day.toString().padLeft(2, '0')}/${date.month.toString().padLeft(2, '0')}/${date.year}'),
          _InfoLine(icon: Icons.access_time, text: '${start.length >= 5 ? start.substring(0, 5) : start} – ${end.length >= 5 ? end.substring(0, 5) : end}'),
        ]),
        if (address.isNotEmpty) ...[
          const SizedBox(height: 8),
          Text(address, style: theme.textTheme.bodySmall?.copyWith(color: theme.colorScheme.onSurfaceVariant)),
        ],
      ]),
    );
  }
}

class _CancellationOptions extends StatelessWidget {
  const _CancellationOptions({required this.appointments, required this.onCancel});

  final List<Map<String, dynamic>> appointments;
  final ValueChanged<Map<String, dynamic>>? onCancel;

  @override
  Widget build(BuildContext context) {
    if (appointments.isEmpty) {
      return const Text('No active appointments.');
    }
    return Column(children: appointments.map((appointment) => Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        _AppointmentConversationCard(appointment: appointment, event: 'BOOKED'),
        const SizedBox(height: 6),
        Align(alignment: Alignment.centerRight, child: OutlinedButton.icon(
          onPressed: onCancel == null ? null : () => onCancel!(appointment),
          icon: const Icon(Icons.cancel_outlined, size: 18),
          label: const Text('Cancel appointment'),
          style: OutlinedButton.styleFrom(foregroundColor: Theme.of(context).colorScheme.error),
        )),
      ]),
    )).toList());
  }
}

class _StatusChip extends StatelessWidget {
  const _StatusChip({required this.label, required this.cancelled});
  final String label;
  final bool cancelled;

  @override
  Widget build(BuildContext context) {
    final color = cancelled ? Theme.of(context).colorScheme.error : Colors.green.shade700;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 5),
      decoration: BoxDecoration(color: color.withValues(alpha: 0.10), borderRadius: BorderRadius.circular(16)),
      child: Text(label, style: Theme.of(context).textTheme.labelSmall?.copyWith(color: color, fontWeight: FontWeight.w600)),
    );
  }
}

class _InfoLine extends StatelessWidget {
  const _InfoLine({required this.icon, required this.text});
  final IconData icon;
  final String text;

  @override
  Widget build(BuildContext context) => Row(mainAxisSize: MainAxisSize.min, children: [
    Icon(icon, size: 15, color: Theme.of(context).colorScheme.onSurfaceVariant),
    const SizedBox(width: 5),
    Text(text, style: Theme.of(context).textTheme.bodySmall),
  ]);
}

String _speechLocaleFor(String text) {
  final normalized = text.toLowerCase();
  const indonesianIndicators = [
    'yang', 'untuk', 'dokter', 'anda', 'saya', 'besok', 'tersedia',
    'jadwal', 'silakan', 'selamat', 'klinik', 'apakah', 'dengan',
  ];
  return indonesianIndicators.any(normalized.contains) ? 'id-ID' : 'en-US';
}
