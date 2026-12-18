import 'package:flutter/material.dart';

import 'doctor_card_data.dart';

class DoctorCard extends StatelessWidget {
  const DoctorCard({required this.doctor, required this.onSelect, super.key});

  final DoctorCardData doctor;
  final VoidCallback onSelect;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Card(
      clipBehavior: Clip.antiAlias,
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                CircleAvatar(
                  radius: 32,
                  backgroundColor: theme.colorScheme.primaryContainer,
                  child: doctor.imageUrl == null || doctor.imageUrl!.trim().isEmpty
                      ? Icon(
                          Icons.person,
                          size: 32,
                          color: theme.colorScheme.primary,
                        )
                      : ClipOval(
                          child: Image.network(
                            doctor.imageUrl!,
                            width: 64,
                            height: 64,
                            fit: BoxFit.cover,
                            errorBuilder: (context, error, stackTrace) => Icon(
                              Icons.person,
                              size: 32,
                              color: theme.colorScheme.primary,
                            ),
                          ),
                        ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(doctor.name, style: theme.textTheme.titleMedium),
                      const SizedBox(height: 4),
                      Text(
                        doctor.specialization,
                        style: theme.textTheme.bodyMedium?.copyWith(
                          color: theme.colorScheme.primary,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                      const SizedBox(height: 4),
                      Text(doctor.clinicName, style: theme.textTheme.bodySmall),
                    ],
                  ),
                ),
              ],
            ),
            const SizedBox(height: 16),
            Row(
              children: [
                const Icon(Icons.work_outline, size: 16),
                const SizedBox(width: 6),
                Text(
                  '${doctor.yearsExperience} years experience',
                  style: theme.textTheme.bodySmall,
                ),
                if (doctor.rating != null) ...[
                  const SizedBox(width: 16),
                  const Icon(Icons.star, size: 16, color: Colors.amber),
                  const SizedBox(width: 4),
                  Text(
                    doctor.rating!.toStringAsFixed(1),
                    style: theme.textTheme.bodySmall,
                  ),
                  if (doctor.reviewCount != null)
                    Text(
                      ' (${doctor.reviewCount})',
                      style: theme.textTheme.bodySmall,
                    ),
                ],
              ],
            ),
            const SizedBox(height: 16),
            SizedBox(
              width: double.infinity,
              child: ElevatedButton(
                onPressed: onSelect,
                child: const Text('Select Doctor'),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
