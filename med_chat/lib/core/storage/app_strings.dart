import 'package:flutter/widgets.dart';
import 'app_locale_controller.dart';

const Map<String, List<String>> _strings = {
  'chat': ['Chat', 'Chat'],
  'services': ['Services', 'Layanan'],
  'status': ['Status', 'Status'],
  'active': ['Active', 'Aktif'],
  'history': ['History', 'Riwayat'],
  'notifications': ['Notifications', 'Notifikasi'],
  'profile': ['Profile', 'Profil'],
  'logout': ['Logout', 'Keluar'],
  'account': ['Account', 'Akun'],
  'settings': ['Settings', 'Pengaturan'],
  'cancel': ['Cancel', 'Batal'],
  'save': ['Save', 'Simpan'],
  'application_language': ['Language', 'Bahasa'],
  'english': ['English', 'Bahasa Inggris'],
  'indonesian': ['Bahasa Indonesia', 'Bahasa Indonesia'],
  'account_information': ['Account Information', 'Informasi Akun'],
  'full_name': ['Full name', 'Nama lengkap'],
  'email': ['Email', 'Email'],
  'username': ['Username', 'Nama pengguna'],
  'user_id': ['User ID', 'ID Pengguna'],
  'login_method': ['Login Method', 'Metode Login'],
  'storage': ['Storage', 'Penyimpanan'],
  'data_privacy': ['Data & Privacy', 'Data & Privasi'],
  'clear_history': ['Clear All Chat History', 'Hapus Semua Riwayat Chat'],
  'developer_settings': ['Developer Settings', 'Pengaturan Developer'],
  'backend_url': ['Backend API base URL', 'URL Dasar API Backend'],
  'save_backend_url': ['Save backend URL', 'Simpan URL Backend'],
  'test_connection': ['Test connection', 'Uji koneksi'],
  'development_environment': ['Development environment', 'Lingkungan pengembangan'],
  'backend_configuration': ['Backend configuration', 'Konfigurasi backend'],
  'build_information': ['Build information', 'Informasi build'],
  'login_failed': ['Login failed', 'Login gagal'],
  'login_failed_message': ['Please check your username and password, then try again.', 'Periksa nama pengguna dan kata sandi Anda, lalu coba lagi.'],
  'ok': ['OK', 'Oke'],
  'search_services': ['Search services...', 'Cari layanan...'],
  'all': ['All', 'Semua'],
  'appointments': ['Appointments', 'Janji temu'],
  'laboratory': ['Laboratory', 'Laboratorium'],
  'pharmacy': ['Pharmacy', 'Apotek'],
  'procedures': ['Procedures', 'Prosedur'],
  'telemedicine': ['Telemedicine', 'Telemedis'],
  'doctor_appointment': ['Doctor Appointment', 'Buat Reservasi'],
  'doctor_appointment_desc': ['Find doctors and book an appointment.', 'Cari dokter dan buat reservasi.'],
  'laboratory_tests': ['Laboratory Tests', 'Hasil Lab'],
  'laboratory_desc': ['View your laboratory results.', 'Lihat hasil pemeriksaan laboratorium Anda.'],
  'medicine_pickup': ['Medicine Pickup', 'Pengambilan Obat'],
  'medicine_pickup_desc': ['View medicines ready for pickup.', 'Lihat obat yang tersedia untuk diambil.'],
  'medical_procedures': ['Medical Procedures', 'Prosedur Medis'],
  'procedures_desc': ['Explore available medical procedures.', 'Lihat prosedur medis yang tersedia.'],
  'telemedicine_desc': ['Consult healthcare professionals online.', 'Konsultasi dengan tenaga kesehatan secara online.'],
  'no_services': ['No services found.', 'Layanan tidak ditemukan.'],
  'coming_soon': ['This service will be available soon.', 'Layanan ini akan segera tersedia.'],
  'no_notifications': ['No notifications yet', 'Belum ada notifikasi'],
  'notifications_desc': ['Important updates and appointment reminders will appear here.', 'Pembaruan penting dan pengingat janji temu akan muncul di sini.'],
  'no_upcoming_appointments': ['No upcoming appointments', 'Belum ada janji temu mendatang'],
  'upcoming_appointments_desc': ['Your confirmed appointments will appear here.', 'Janji temu yang telah dikonfirmasi akan muncul di sini.'],
  'no_appointment_history': ['No appointment history', 'Belum ada riwayat janji temu'],
  'appointment_history_desc': ['Completed, cancelled and expired appointments will appear here.', 'Janji temu yang selesai, dibatalkan, atau kedaluwarsa akan muncul di sini.'],
  'please_sign_in_appointments': ['Please sign in to view your appointments.', 'Silakan masuk untuk melihat janji temu Anda.'],
  'unable_read_appointments': ['Unable to read local appointments.', 'Tidak dapat membaca data janji temu lokal.'],
  'refresh_appointments': ['Refresh appointments', 'Muat ulang janji temu'],
  'book_appointment': ['Book an appointment', 'Buat Reservasi'],
  'find_doctor': ['Find a doctor', 'Cari Dokter'],
  'choose_specialty_date_doctor_time': ['Choose a specialty, date, doctor and practice session.', 'Pilih spesialisasi, tanggal, dokter, dan jadwal praktik.'],
  'medical_specialty': ['Medical specialty', 'Spesialisasi medis'],
  'appointment_date': ['Appointment date', 'Tanggal'],
  'available_doctors': ['Available doctors', 'Dokter yang tersedia'],
  'no_doctors_available_date': ['No doctors are available for this date.', 'Tidak ada dokter yang tersedia pada tanggal ini.'],
  'available_time_slots': ['Practice schedule', 'Jadwal praktik'],
  'reason_visit_optional': ['Reason for visit (optional)', 'Alasan kunjungan (opsional)'],
  'tap_to_speak': ['Tap to speak', 'Ketuk untuk berbicara'],
  'select_date': ['Select date', 'Pilih tanggal'],
  'no_available_time_slots': ['No practice sessions available.', 'Tidak ada jadwal praktik yang tersedia.'],
};

extension AppStrings on BuildContext {
  bool get isIndonesian =>
      dependOnInheritedWidgetOfExactType<_LocaleScope>()?.isIndonesian ?? false;

  String tr(String key) {
    final locale = dependOnInheritedWidgetOfExactType<_LocaleScope>();
    final isId = locale?.isIndonesian ?? false;
    final values = _strings[key];
    if (values == null) return key;
    return values[isId ? 1 : 0];
  }
}

class AppLocaleScope extends StatelessWidget {
  const AppLocaleScope({required this.controller, required this.child, super.key});
  final AppLocaleController controller;
  final Widget child;
  @override
  Widget build(BuildContext context) => AnimatedBuilder(
    animation: controller,
    builder: (context, _) => _LocaleScope(isIndonesian: controller.isIndonesian, child: child),
  );
}

class _LocaleScope extends InheritedWidget {
  const _LocaleScope({required this.isIndonesian, required super.child});
  final bool isIndonesian;
  @override
  bool updateShouldNotify(_LocaleScope oldWidget) => oldWidget.isIndonesian != isIndonesian;
}
