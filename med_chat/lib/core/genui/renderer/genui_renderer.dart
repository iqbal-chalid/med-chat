import 'package:flutter/material.dart';

import '../actions/genui_action_handler.dart';
import '../catalog/genui_catalog.dart';
import '../../storage/app_strings.dart';

/// Renders registered, typed GENUI components from declarative data.
/// Unknown component types are rejected with a safe fallback.
class GenUiRenderer extends StatelessWidget {
  const GenUiRenderer({
    required this.type,
    required this.props,
    required this.onAction,
    super.key,
  });

  final String type;
  final Map<String, dynamic> props;
  final GenUiActionCallback onAction;

  String _formatDate(DateTime date, BuildContext context) {
    if (!context.isIndonesian) {
      return MaterialLocalizations.of(context).formatMediumDate(date);
    }
    const months = [
      'Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni',
      'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember',
    ];
    return '${date.day} ${months[date.month - 1]} ${date.year}';
  }

  Widget _doctorAvatar(Map<String, dynamic> item) {
    final photoUrl = item['doctor_photo_url'] as String?;
    if (photoUrl == null || photoUrl.trim().isEmpty) {
      return const Icon(Icons.person_outline);
    }
    return ClipOval(
      child: Image.network(
        photoUrl,
        width: 40,
        height: 40,
        fit: BoxFit.cover,
        errorBuilder: (context, error, stackTrace) =>
            const Icon(Icons.person_outline),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    if (!GenUiCatalog.supports(type)) {
      return const Card(
        child: Padding(
          padding: EdgeInsets.all(12),
          child: Text('This interaction is not supported by this app version.'),
        ),
      );
    }

    switch (type) {
      case 'specialty_picker':
        final items = (props['items'] as List? ?? const [])
            .map((item) => Map<String, dynamic>.from(item as Map))
            .toList();
        final selected = props['selected_id'] as int?;
        return DropdownButtonFormField<int>(
          initialValue: items.any((item) => item['id'] == selected)
              ? selected
              : null,
          decoration: InputDecoration(
            labelText: context.tr('medical_specialty'),
            border: const OutlineInputBorder(),
          ),
          items: items
              .map((item) => DropdownMenuItem<int>(
                    value: item['id'] as int,
                    child: Text(item['name'] as String? ?? ''),
                  ))
              .toList(),
          onChanged: (value) => onAction('select_specialty', value),
        );
      case 'doctor_picker':
        final items = (props['items'] as List? ?? const [])
            .map((item) => Map<String, dynamic>.from(item as Map))
            .toList();
        final selected = props['selected_id'] as int?;
        if (items.isEmpty) {
          return Text(context.tr('no_doctors_available_date'));
        }
        return Column(
          children: items.map((item) {
            final id = item['id'] as int;
            final isSelected = id == selected;
            final fee = item['consultation_fee']?.toString();
            return Card(
              child: ListTile(
                selected: isSelected,
                leading: CircleAvatar(
                  backgroundColor: Theme.of(context).colorScheme.primaryContainer,
                  child: _doctorAvatar(item),
                ),
                title: Text(item['doctor_name'] as String? ?? 'Doctor'),
                subtitle: Text([
                  item['specialty_name'] ?? '',
                  item['facility_name'] ?? '',
                  if (fee != null && fee.isNotEmpty) 'Fee: Rp $fee',
                ].where((value) => value.toString().isNotEmpty).join(' • ')),
                trailing: isSelected ? const Icon(Icons.check_circle) : null,
                onTap: () => onAction('select_doctor', id),
              ),
            );
          }).toList(),
        );
      case 'appointment_date_picker':
        final date = props['date'] as DateTime;
        return ListTile(
          contentPadding: EdgeInsets.zero,
          title: Text(context.tr('appointment_date')),
          subtitle: Text(_formatDate(date, context)),
          trailing: const Icon(Icons.calendar_month),
          onTap: () async {
            final selected = await showDatePicker(
              context: context,
              initialDate: date,
              firstDate: DateTime.now(),
              lastDate: DateTime.now().add(const Duration(days: 180)),
            );
            if (selected != null) onAction('select_date', selected);
          },
        );
      case 'time_slot_picker':
        final sessions = (props['items'] as List? ?? const [])
            .map((item) => Map<String, dynamic>.from(item as Map))
            .toList();
        final selected = props['selected'] as String?;
        if (sessions.isEmpty) return Text(context.tr('no_available_time_slots'));
        return Wrap(
          spacing: 8,
          runSpacing: 8,
          children: sessions.map((session) {
            final start = session['start_time'] as String;
            final end = session['end_time'] as String;
            final label = '${start.substring(0, 5)} – ${end.substring(0, 5)}';
            return ChoiceChip(
              label: Text(label),
              selected: selected == start,
              onSelected: (_) => onAction('select_time_slot', start),
            );
          }).toList(),
        );
      case 'booking_summary':
        final rows = Map<String, dynamic>.from(props['rows'] as Map? ?? const {});
        return Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: rows.entries
                  .map((entry) => Padding(
                        padding: const EdgeInsets.symmetric(vertical: 4),
                        child: Row(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            SizedBox(width: 104, child: Text(entry.key, style: Theme.of(context).textTheme.bodySmall)),
                            Expanded(child: Text(entry.value.toString())),
                          ],
                        ),
                      ))
                  .toList(),
            ),
          ),
        );
      case 'confirm_booking_button':
        return SizedBox(
          width: double.infinity,
          child: FilledButton.icon(
            onPressed: props['enabled'] == true
                ? () => onAction('confirm_booking', null)
                : null,
            icon: const Icon(Icons.event_available),
            label: Text(props['label'] as String? ?? 'Confirm appointment'),
          ),
        );
      default:
        return const SizedBox.shrink();
    }
  }
}
