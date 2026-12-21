import 'dart:async';

import 'package:dio/dio.dart';

import '../../../core/database/app_database.dart';
import '../../../core/utils/uuid.dart';

class AppointmentRepository {
  AppointmentRepository(this._database, this._dio);

  final AppDatabase _database;
  final Dio _dio;
  final StreamController<void> _localChanges = StreamController<void>.broadcast();

  Future<Map<String, dynamic>> getBookingUiDefinition() async {
    final response = await _dio.get('/api/healthcare/booking-ui/');
    return Map<String, dynamic>.from(response.data as Map);
  }

  Future<List<Map<String, dynamic>>> getSpecialties() async {
    final response = await _dio.get('/api/healthcare/specialties/');
    return _asMapList(response.data);
  }

  Future<List<Map<String, dynamic>>> getDoctors({
    required int specialtyId,
    required DateTime date,
  }) async {
    final response = await _dio.get(
      '/api/healthcare/doctors/',
      queryParameters: {
        'specialty_id': specialtyId,
        'date': _dateOnly(date),
      },
    );
    return _asMapList(response.data);
  }

  Future<Map<String, dynamic>> getAvailability({
    required int assignmentId,
    required DateTime date,
  }) async {
    final response = await _dio.get(
      '/api/healthcare/availability/',
      queryParameters: {
        'assignment_id': assignmentId,
        'date': _dateOnly(date),
      },
    );
    return Map<String, dynamic>.from(response.data as Map);
  }

  Future<Map<String, dynamic>> book({
    required String userId,
    required int assignmentId,
    required DateTime date,
    required String startTime,
    String? clientBookingKey,
    String reason = '',
    String patientNotes = '',
  }) async {
    final bookingKey = clientBookingKey ?? generateUuidV4();
    final response = await _dio.post(
      '/api/healthcare/appointments/',
      data: {
        'assignment_id': assignmentId,
        'appointment_date': _dateOnly(date),
        'start_time': startTime,
        'booking_key': bookingKey,
        'reason': reason,
        'patient_notes': patientNotes,
      },
    );
    final appointment = Map<String, dynamic>.from(response.data as Map);
    await _saveLocal(userId: userId, appointment: appointment, bookingKey: bookingKey);
    return appointment;
  }

  Future<void> refresh(String userId) async {
    final response = await _dio.get('/api/healthcare/appointments/');
    for (final appointment in _asMapList(response.data)) {
      await _saveLocal(
        userId: userId,
        appointment: appointment,
        bookingKey: 'server-${appointment['id']}',
      );
    }
  }

  Future<void> recordConversationEvent({
    required String conversationId,
    required String eventType,
    required String appointmentId,
  }) async {
    await _dio.post(
      '/api/conversations/$conversationId/appointment-events/',
      data: {
        'event_type': eventType,
        'appointment_id': appointmentId,
      },
    );
  }

  Future<void> cancel(String userId, String appointmentId, {String reason = ''}) async {
    final response = await _dio.post(
      '/api/healthcare/appointments/$appointmentId/cancel/',
      data: {'reason': reason},
    );
    await _saveLocal(
      userId: userId,
      appointment: Map<String, dynamic>.from(response.data as Map),
      bookingKey: 'server-$appointmentId',
    );
  }

  Stream<List<Map<String, dynamic>>> watchLocal(String userId) async* {
    yield await _readLocal(userId);
    await for (final _ in _localChanges.stream) {
      yield await _readLocal(userId);
    }
  }

  Future<List<Map<String, dynamic>>> _readLocal(String userId) async {
    final rows = await _database.getAppointments(userId);
    return rows.map((row) => row.data).toList(growable: false);
  }

  Future<void> dispose() => _localChanges.close();

  Future<void> _saveLocal({
    required String userId,
    required Map<String, dynamic> appointment,
    required String bookingKey,
  }) async {
    await _database.upsertAppointment({
      'remote_id': appointment['id'].toString(),
      'booking_key': bookingKey,
      'user_id': userId,
      'assignment_id': appointment['assignment_id'],
      'booking_number': appointment['booking_number'] ?? '',
      'queue_number': appointment['queue_number'] ?? 0,
      'doctor_name': appointment['doctor_name'] ?? '',
      'facility_name': appointment['facility_name'] ?? '',
      'facility_address': appointment['facility_address'] ?? '',
      'specialty_name': appointment['specialty_name'] ?? '',
      'appointment_date': appointment['appointment_date'],
      'scheduled_end_at': appointment['scheduled_end_at'] ?? '',
      'start_time': _timeOnly(appointment['start_time']),
      'end_time': _timeOnly(appointment['end_time']),
      'consultation_fee': appointment['consultation_fee']?.toString() ?? '0',
      'status': appointment['status'],
      'reason': appointment['reason'] ?? '',
      'patient_notes': appointment['patient_notes'] ?? '',
      'created_at': appointment['created_at'] ?? DateTime.now().toIso8601String(),
      'updated_at': appointment['updated_at'] ?? DateTime.now().toIso8601String(),
    });
    _localChanges.add(null);
  }

  static List<Map<String, dynamic>> _asMapList(dynamic value) {
    if (value is! List) return const [];
    return value.map((item) => Map<String, dynamic>.from(item as Map)).toList();
  }

  static String _dateOnly(DateTime value) =>
      '${value.year.toString().padLeft(4, '0')}-${value.month.toString().padLeft(2, '0')}-${value.day.toString().padLeft(2, '0')}';

  static String _timeOnly(dynamic value) => value.toString().substring(0, 5);
}
