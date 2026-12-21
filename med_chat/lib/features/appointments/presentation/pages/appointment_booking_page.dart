import 'package:dio/dio.dart';
import 'package:flutter/material.dart';

import '../../../../core/genui/actions/genui_action_handler.dart';
import '../../../../core/genui/processor/genui_processor.dart';
import '../../../../core/genui/renderer/genui_renderer.dart';
import '../../../../core/utils/uuid.dart';
import '../../../../core/storage/app_strings.dart';
import '../../data/appointment_repository.dart';

class _BookingConfirmationDetail extends StatelessWidget {
  const _BookingConfirmationDetail({
    required this.icon,
    required this.text,
  });

  final IconData icon;
  final String text;

  @override
  Widget build(BuildContext context) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.center,
      children: [
        Icon(
          icon,
          size: 18,
          color: Theme.of(context).colorScheme.onSurfaceVariant,
        ),
        const SizedBox(width: 10),
        Expanded(child: Text(text)),
      ],
    );
  }
}

class AppointmentBookingPage extends StatefulWidget {
  const AppointmentBookingPage({
    required this.repository,
    required this.userId,
    super.key,
  });

  final AppointmentRepository repository;
  final String userId;

  @override
  State<AppointmentBookingPage> createState() => _AppointmentBookingPageState();
}

class _AppointmentBookingPageState extends State<AppointmentBookingPage> {
  late final GenUiActionHandler _actionHandler;
  final _reasonController = TextEditingController();

  List<Map<String, dynamic>> _specialties = [];
  final Map<String, Map<String, dynamic>> _uiComponents = {};
  List<Map<String, dynamic>> _doctors = [];
  List<Map<String, dynamic>> _slots = [];
  int? _specialtyId;
  int? _assignmentId;
  Map<String, dynamic>? _selectedDoctor;
  String? _selectedTime;
  DateTime _selectedDate = DateTime.now().add(const Duration(days: 1));
  bool _loading = true;
  bool _loadingDoctors = false;
  bool _loadingSlots = false;
  bool _booking = false;
  String? _bookingKey;
  String? _error;

  @override
  void initState() {
    super.initState();
    _actionHandler = GenUiActionHandler(_onGenUiAction);
    _loadSpecialties();
  }

  @override
  void dispose() {
    _reasonController.dispose();
    super.dispose();
  }

  Future<void> _loadSpecialties() async {
    try {
      final uiDefinition = await widget.repository.getBookingUiDefinition();
      final result = await widget.repository.getSpecialties();
      final definitions = GenUiProcessor().process(uiDefinition);
      if (!mounted) return;
      setState(() {
        _specialties = result;
        _uiComponents
          ..clear()
          ..addAll(definitions);
        _loading = false;
        _error = result.isEmpty ? 'No medical specialties are currently available.' : null;
      });
    } catch (error) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = _errorMessage(error);
      });
    }
  }

  Future<void> _loadDoctors() async {
    final specialtyId = _specialtyId;
    if (specialtyId == null) return;
    setState(() {
      _loadingDoctors = true;
      _doctors = [];
      _slots = [];
      _assignmentId = null;
      _selectedDoctor = null;
      _selectedTime = null;
      _error = null;
    });
    try {
      final result = await widget.repository.getDoctors(
        specialtyId: specialtyId,
        date: _selectedDate,
      );
      if (!mounted) return;
      setState(() {
        _doctors = result;
        _loadingDoctors = false;
      });
    } catch (error) {
      if (!mounted) return;
      setState(() {
        _loadingDoctors = false;
        _error = _errorMessage(error);
      });
    }
  }

  Future<void> _loadSlots() async {
    final assignmentId = _assignmentId;
    if (assignmentId == null) return;
    setState(() {
      _loadingSlots = true;
      _slots = [];
      _selectedTime = null;
      _error = null;
    });
    try {
      final result = await widget.repository.getAvailability(
        assignmentId: assignmentId,
        date: _selectedDate,
      );
      if (!mounted) return;
      setState(() {
        _slots = (result['sessions'] as List? ?? const [])
            .map((item) => Map<String, dynamic>.from(item as Map))
            .toList();
        _loadingSlots = false;
      });
    } catch (error) {
      if (!mounted) return;
      setState(() {
        _loadingSlots = false;
        _error = _errorMessage(error);
      });
    }
  }

  void _onGenUiAction(String action, Object? value) {
    switch (action) {
      case 'select_specialty':
        setState(() {
          _specialtyId = value as int?;
          _bookingKey = null;
        });
        _loadDoctors();
        break;
      case 'select_doctor':
        setState(() {
          _assignmentId = value as int?;
          _bookingKey = null;
          _selectedDoctor = _doctors.firstWhere(
            (doctor) => doctor['id'] == value,
          );
        });
        _loadSlots();
        break;
      case 'select_date':
        setState(() {
          _selectedDate = value as DateTime;
          _bookingKey = null;
          _selectedDoctor = null;
          _assignmentId = null;
          _selectedTime = null;
          _slots = [];
        });
        if (_specialtyId != null) _loadDoctors();
        break;
      case 'select_time_slot':
        setState(() {
          _selectedTime = value as String?;
          _bookingKey = null;
        });
        break;
      case 'confirm_booking':
        _confirmBooking();
        break;
    }
  }

  Future<void> _confirmBooking() async {
    final doctor = _selectedDoctor;
    final assignmentId = _assignmentId;
    final time = _selectedTime;
    if (doctor == null || assignmentId == null || time == null) return;

    final selectedSession = _slots.firstWhere(
      (session) => session['start_time'] == time,
      orElse: () => <String, dynamic>{},
    );
    final sessionEnd = selectedSession['end_time']?.toString() ?? '';
    final sessionLabel = sessionEnd.isEmpty ? time : '$time–$sessionEnd';
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Confirm reservation'),
        content: Text(
          'Reserve ${doctor['doctor_name']} at ${doctor['facility_name']} on '
          '${_selectedDate.toLocal().toString().split(' ').first} '
          'during $sessionLabel?',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Review'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Confirm booking'),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;

    final bookingKey = _bookingKey ??= generateUuidV4();
    setState(() {
      _booking = true;
      _error = null;
    });
    try {
      final appointment = await widget.repository.book(
        userId: widget.userId,
        assignmentId: assignmentId,
        date: _selectedDate,
        startTime: time,
        clientBookingKey: bookingKey,
        reason: _reasonController.text.trim(),
      );
      _bookingKey = null;
      if (!mounted) return;
      await _showBookingSuccessDialog(appointment);
      if (!mounted) return;
      Navigator.of(context).pop(appointment);
    } catch (error) {
      if (!mounted) return;
      setState(() {
        _booking = false;
        _error = _errorMessage(error);
      });
    }
  }

  Future<void> _showBookingSuccessDialog(
    Map<String, dynamic> appointment,
  ) async {
    final doctorName =
        appointment['doctor_name']?.toString().trim().isNotEmpty == true
            ? appointment['doctor_name'].toString()
            : _selectedDoctor?['doctor_name']?.toString() ?? 'Doctor';

    final rawDate = appointment['appointment_date']?.toString();
    final appointmentDate = rawDate == null
        ? _selectedDate
        : DateTime.tryParse(rawDate) ?? _selectedDate;
    final startTime = _formatTime(
      appointment['start_time']?.toString() ?? _selectedTime ?? '',
    );
    final selectedSlot = _slots.where(
      (slot) => slot['start_time'] == _selectedTime,
    );
    final fallbackEndTime = selectedSlot.isEmpty
        ? ''
        : selectedSlot.first['end_time']?.toString() ?? '';
    final endTime = _formatTime(
      appointment['end_time']?.toString() ?? fallbackEndTime,
    );
    final timeLabel = endTime.isEmpty ? startTime : '$startTime–$endTime';

    await showDialog<void>(
      context: context,
      barrierDismissible: false,
      builder: (dialogContext) => AlertDialog(
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Container(
              width: 56,
              height: 56,
              decoration: BoxDecoration(
                color: Theme.of(dialogContext).colorScheme.primaryContainer,
                shape: BoxShape.circle,
              ),
              child: Icon(
                Icons.check_circle_outline_rounded,
                size: 34,
                color: Theme.of(dialogContext).colorScheme.primary,
              ),
            ),
            const SizedBox(height: 16),
            Text(
              'Reservasi Berhasil!',
              textAlign: TextAlign.center,
              style: Theme.of(dialogContext).textTheme.titleLarge?.copyWith(
                    fontWeight: FontWeight.w700,
                  ),
            ),
            const SizedBox(height: 6),
            Text(
              'Reservasi Anda berhasil dibuat.',
              textAlign: TextAlign.center,
              style: Theme.of(dialogContext).textTheme.bodyMedium?.copyWith(
                    color: Theme.of(dialogContext).colorScheme.onSurfaceVariant,
                  ),
            ),
            const SizedBox(height: 20),
            Align(
              alignment: Alignment.centerLeft,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    doctorName,
                    style: Theme.of(dialogContext)
                        .textTheme
                        .titleMedium
                        ?.copyWith(fontWeight: FontWeight.w600),
                  ),
                  const SizedBox(height: 10),
                  _BookingConfirmationDetail(
                    icon: Icons.calendar_today_outlined,
                    text: _formatIndonesianDate(appointmentDate),
                  ),
                  const SizedBox(height: 8),
                  _BookingConfirmationDetail(
                    icon: Icons.access_time_rounded,
                    text: timeLabel,
                  ),
                  const SizedBox(height: 8),
                  _BookingConfirmationDetail(
                    icon: Icons.confirmation_number_outlined,
                    text: 'Nomor antrean: ${appointment['queue_number'] ?? '-'}',
                  ),
                  const SizedBox(height: 8),
                  _BookingConfirmationDetail(
                    icon: Icons.qr_code_rounded,
                    text: 'Nomor reservasi: ${appointment['booking_number'] ?? '-'}',
                  ),
                ],
              ),
            ),
          ],
        ),
        actions: [
          SizedBox(
            width: double.infinity,
            child: FilledButton(
              onPressed: () => Navigator.of(dialogContext).pop(),
              child: const Text('OK'),
            ),
          ),
        ],
        actionsPadding: const EdgeInsets.fromLTRB(24, 0, 24, 20),
      ),
    );
  }

  String _formatTime(String value) {
    if (value.length >= 5) return value.substring(0, 5);
    return value;
  }

  String _formatIndonesianDate(DateTime date) {
    const weekdays = [
      'Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu', 'Minggu',
    ];
    const months = [
      'Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni',
      'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember',
    ];
    return '${weekdays[date.weekday - 1]}, ${date.day} '
        '${months[date.month - 1]} ${date.year}';
  }

  String _errorMessage(Object error) {
    if (error is DioException) {
      final data = error.response?.data;
      if (data is Map && data['detail'] != null) return data['detail'].toString();
      if (data is Map) return data.values.expand((value) => value is List ? value : [value]).join('\n');
      return error.message ?? 'Unable to connect to the booking service.';
    }
    return error.toString().replaceFirst('Exception: ', '');
  }

  Widget _component(
    String id,
    String fallbackType,
    Map<String, dynamic> props,
  ) {
    final definition = _uiComponents[id];
    final declaredProps = Map<String, dynamic>.from(
      definition?['props'] as Map? ?? const {},
    );
    return GenUiRenderer(
      type: definition?['type'] as String? ?? fallbackType,
      props: {...declaredProps, ...props},
      onAction: _actionHandler.dispatch,
    );
  }

  @override
  Widget build(BuildContext context) {
    final selectedSpecialty = _specialties.where((item) => item['id'] == _specialtyId);
    final selectedSpecialtyName = selectedSpecialty.isEmpty ? '' : selectedSpecialty.first['name'].toString();
    final doctor = _selectedDoctor;
    final selectedSlot = _slots.where((slot) => slot['start_time'] == _selectedTime);
    final selectedEnd = selectedSlot.isEmpty ? '' : selectedSlot.first['end_time'].toString();

    if (_loading) {
      return const Scaffold(body: Center(child: CircularProgressIndicator()));
    }

    return Scaffold(
      appBar: AppBar(title: Text(context.tr('book_appointment'))),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Text(context.tr('find_doctor'), style: Theme.of(context).textTheme.titleLarge),
            const SizedBox(height: 8),
            Text(context.tr('choose_specialty_date_doctor_time')),
            const SizedBox(height: 20),
            _component('specialty', 'specialty_picker', {
              'items': _specialties,
              'selected_id': _specialtyId,
            }),
            const SizedBox(height: 8),
            _component('date', 'appointment_date_picker', {'date': _selectedDate}),
            if (_loadingDoctors || _loadingSlots)
              const Padding(
                padding: EdgeInsets.all(16),
                child: Center(child: CircularProgressIndicator()),
              ),
            if (_specialtyId != null && !_loadingDoctors) ...[
              const SizedBox(height: 12),
              Text(context.tr('available_doctors'), style: Theme.of(context).textTheme.titleMedium),
              const SizedBox(height: 8),
              _component('doctor', 'doctor_picker', {
                'items': _doctors,
                'selected_id': _assignmentId,
              }),
            ],
            if (doctor != null && !_loadingSlots) ...[
              const SizedBox(height: 16),
              Text('Pilih jadwal praktik', style: Theme.of(context).textTheme.titleMedium),
              const SizedBox(height: 8),
              _component('time', 'time_slot_picker', {
                'items': _slots,
                'selected': _selectedTime,
              }),
              const SizedBox(height: 16),
              TextField(
                controller: _reasonController,
                decoration: InputDecoration(
                  labelText: context.tr('reason_visit_optional'),
                  border: OutlineInputBorder(),
                ),
                maxLength: 255,
              ),
            ],
            if (doctor != null && _selectedTime != null) ...[
              const SizedBox(height: 8),
              _component('summary', 'booking_summary', {
                  'rows': {
                    'Specialty': selectedSpecialtyName,
                    'Doctor': doctor['doctor_name'],
                    'Facility': doctor['facility_name'],
                    'Tanggal': _selectedDate.toLocal().toString().split(' ').first,
                    'Jadwal praktik': '$_selectedTime – $selectedEnd',
                    'Fee': 'Rp ${doctor['consultation_fee'] ?? '0'}',
                  },
                }),
              const SizedBox(height: 12),
              if (_booking)
                const Center(child: CircularProgressIndicator())
              else
                _component('confirm', 'confirm_booking_button', {'enabled': true}),
            ],
            if (_error != null) ...[
              const SizedBox(height: 16),
              Text(_error!, style: TextStyle(color: Theme.of(context).colorScheme.error)),
            ],
          ],
        ),
      ),
    );
  }
}
