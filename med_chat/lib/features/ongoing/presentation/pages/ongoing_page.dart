import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

import '../../../../core/theme/app_colors.dart';
import '../../../../core/storage/app_strings.dart';
import '../../../appointments/data/appointment_repository.dart';
import '../../../auth/presentation/cubit/auth_cubit.dart';

class OngoingPage extends StatefulWidget {
  const OngoingPage({super.key});

  @override
  State<OngoingPage> createState() => _OngoingPageState();
}

class _OngoingPageState extends State<OngoingPage> {
  bool _refreshStarted = false;
  Timer? _expiryTimer;

  @override
  void initState() {
    super.initState();
    // Re-evaluate derived expiry while the Status page remains visible.
    _expiryTimer = Timer.periodic(const Duration(minutes: 1), (_) {
      if (mounted) setState(() {});
    });
  }

  @override
  void dispose() {
    _expiryTimer?.cancel();
    super.dispose();
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (_refreshStarted) return;
    _refreshStarted = true;
    _refreshFromServer();
  }

  Future<void> _refreshFromServer() async {
    final userId = context.read<AuthCubit>().state.user?.id;
    if (userId == null) return;
    try {
      await context.read<AppointmentRepository>().refresh(userId);
    } catch (_) {
      // Cached appointments remain visible when the device is offline.
    }
  }

  DateTime _appointmentEnd(Map<String, dynamic> row) {
    final scheduledEndAt = row['scheduled_end_at'] as String? ?? '';
    if (scheduledEndAt.isNotEmpty) return DateTime.parse(scheduledEndAt);
    return DateTime.parse('${row['appointment_date']} ${row['end_time']}');
  }

  bool _isActive(Map<String, dynamic> row, DateTime now) {
    return row['status'] == 'CONFIRMED' && _appointmentEnd(row).isAfter(now);
  }

  String _displayStatus(Map<String, dynamic> row, DateTime now) {
    if (row['status'] == 'CONFIRMED' && !_appointmentEnd(row).isAfter(now)) {
      return 'Expired';
    }
    switch (row['status']) {
      case 'CONFIRMED':
        return 'Confirmed';
      case 'CANCELLED':
        return 'Cancelled';
      case 'COMPLETED':
        return 'Completed';
      case 'NO_SHOW':
        return 'No show';
      default:
        return row['status'].toString();
    }
  }

  @override
  Widget build(BuildContext context) {
    final userId = context.watch<AuthCubit>().state.user?.id;
    if (userId == null) {
      return Scaffold(body: Center(child: Text(context.tr('please_sign_in_appointments'))));
    }

    final repository = context.read<AppointmentRepository>();
    return DefaultTabController(
      length: 2,
      child: Scaffold(
        body: StreamBuilder<List<Map<String, dynamic>>>(
          stream: repository.watchLocal(userId),
          builder: (context, snapshot) {
            if (snapshot.hasError) {
              return Center(child: Text(context.tr('unable_read_appointments')));
            }
            if (!snapshot.hasData) {
              return const Center(child: CircularProgressIndicator());
            }
            final rows = snapshot.data!;
            final now = DateTime.now();
            final active = rows.where((row) => _isActive(row, now)).toList();
            final history = rows.where((row) => !_isActive(row, now)).toList()
              ..sort((a, b) => _appointmentEnd(b).compareTo(_appointmentEnd(a)));

            return Column(
              children: [
                Material(
                  child: Row(children: [
                    Expanded(child: TabBar(tabs: [Tab(text: context.tr('active')), Tab(text: context.tr('history'))])),
                    IconButton(tooltip: context.tr('refresh_appointments'), onPressed: _refreshFromServer, icon: const Icon(Icons.refresh)),
                  ]),
                ),
                Expanded(child: TabBarView(
              children: [
                _AppointmentList(
                  rows: active,
                  emptyIcon: Icons.event_available_outlined,
                  emptyTitle: context.tr('no_upcoming_appointments'),
                  emptyMessage: context.tr('upcoming_appointments_desc'),
                  statusFor: (row) => _displayStatus(row, now),
                  onCancel: (row) => _cancel(repository, userId, row),
                  showCancel: true,
                ),
                _AppointmentList(
                  rows: history,
                  emptyIcon: Icons.history,
                  emptyTitle: context.tr('no_appointment_history'),
                  emptyMessage: context.tr('appointment_history_desc'),
                  statusFor: (row) => _displayStatus(row, now),
                  showCancel: false,
                ),
              ],
            )),
              ],
            );
          },
        ),
      ),
    );
  }

  Future<void> _cancel(
    AppointmentRepository repository,
    String userId,
    Map<String, dynamic> row,
  ) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Cancel appointment?'),
        content: const Text('This will cancel your confirmed appointment.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Keep appointment')),
          FilledButton(onPressed: () => Navigator.pop(context, true), child: const Text('Cancel appointment')),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;
    try {
      await repository.cancel(userId, row['remote_id'].toString());
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Appointment cancelled.')));
    } catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Unable to cancel appointment: $error')));
    }
  }
}

class _AppointmentList extends StatelessWidget {
  const _AppointmentList({
    required this.rows,
    required this.emptyIcon,
    required this.emptyTitle,
    required this.emptyMessage,
    required this.statusFor,
    required this.showCancel,
    this.onCancel,
  });

  final List<Map<String, dynamic>> rows;
  final IconData emptyIcon;
  final String emptyTitle;
  final String emptyMessage;
  final String Function(Map<String, dynamic>) statusFor;
  final bool showCancel;
  final Future<void> Function(Map<String, dynamic>)? onCancel;

  @override
  Widget build(BuildContext context) {
    if (rows.isEmpty) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(32),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(emptyIcon, size: 48, color: AppColors.textDisabled),
              const SizedBox(height: 16),
              Text(emptyTitle, style: Theme.of(context).textTheme.titleMedium),
              const SizedBox(height: 8),
              Text(emptyMessage, textAlign: TextAlign.center),
            ],
          ),
        ),
      );
    }

    return ListView.separated(
      padding: const EdgeInsets.fromLTRB(16, 16, 16, 96),
      itemCount: rows.length,
      separatorBuilder: (_, _) => const SizedBox(height: 8),
      itemBuilder: (context, index) {
        final row = rows[index];
        final date = DateTime.parse(row['appointment_date'].toString());
        return Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const CircleAvatar(child: Icon(Icons.medical_services_outlined)),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(row['doctor_name'].toString(), style: Theme.of(context).textTheme.titleMedium),
                          Text(row['specialty_name'].toString()),
                          Text(row['facility_name'].toString(), style: Theme.of(context).textTheme.bodySmall),
                        ],
                      ),
                    ),
                    Chip(label: Text(statusFor(row))),
                  ],
                ),
                const Divider(height: 24),
                Row(
                  children: [
                    const Icon(Icons.calendar_today_outlined, size: 16),
                    const SizedBox(width: 8),
                    Text('${date.day}/${date.month}/${date.year}'),
                    const SizedBox(width: 16),
                    const Icon(Icons.access_time, size: 16),
                    const SizedBox(width: 8),
                    Text('${row['start_time']} – ${row['end_time']}'),
                  ],
                ),
                const SizedBox(height: 8),
                Wrap(
                  spacing: 12,
                  runSpacing: 4,
                  children: [
                    Text(
                      'No. antrean: ${row['queue_number'] ?? '-'}',
                      style: Theme.of(context).textTheme.bodyMedium?.copyWith(fontWeight: FontWeight.w600),
                    ),
                    Text(
                      'No. reservasi: ${row['booking_number'] ?? '-'}',
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                  ],
                ),
                if ((row['facility_address'] as String? ?? '').isNotEmpty) ...[
                  const SizedBox(height: 8),
                  Text(row['facility_address'].toString(), style: Theme.of(context).textTheme.bodySmall),
                ],
                if (showCancel && onCancel != null && row['status'] == 'CONFIRMED') ...[
                  const SizedBox(height: 8),
                  Align(
                    alignment: Alignment.centerRight,
                    child: TextButton.icon(
                      onPressed: () => onCancel!(row),
                      icon: const Icon(Icons.event_busy_outlined),
                      label: const Text('Cancel'),
                    ),
                  ),
                ],
              ],
            ),
          ),
        );
      },
    );
  }
}
