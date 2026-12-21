# Booking confirmation dialog update

## Behavior

- The confirmation dialog appears only after Django successfully creates the appointment and the client persists the returned appointment locally.
- It displays only the doctor's name, appointment date, and appointment time.
- The dialog is not dismissible by tapping outside it; the user closes it with **OK**.
- After **OK**, the booking page returns the created appointment to its caller. When booking was opened from Chat, Chat then records the booking event and refreshes the conversation so the appointment card appears.
- The full appointment information remains available in the appointment card and Status/Ongoing views.
- Booking failures continue to show the existing error state and do not display a success dialog.

## Changed files

- `med_chat/lib/features/appointments/presentation/pages/appointment_booking_page.dart`
- `docs/backends/django_chat/HEALTHCARE.md`
- `docs/med_chat/README.md`
- `README.md`

## Verification

The source archive was checked for ZIP integrity before modification. The updated archive is checked again after packaging. Flutter analysis and tests could not be run in this environment because the Flutter/Dart CLI is unavailable.
