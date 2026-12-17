/// Allowlisted GENUI component catalog for the mobile client.
/// Backend payloads may reference these logical IDs, never Dart class names.
class GenUiCatalog {
  static const componentTypes = <String>{
    'specialty_picker',
    'doctor_picker',
    'appointment_date_picker',
    'time_slot_picker',
    'booking_summary',
    'confirm_booking_button',
  };

  static bool supports(String type) => componentTypes.contains(type);
}
