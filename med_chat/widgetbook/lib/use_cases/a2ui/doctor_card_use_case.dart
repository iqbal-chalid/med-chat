import 'package:flutter/material.dart';
import 'package:med_chat/core/a2ui/components/doctor_card/doctor_card.dart';
import 'package:med_chat/core/a2ui/components/doctor_card/doctor_card_data.dart';

class DoctorCardUseCase extends StatelessWidget {
  const DoctorCardUseCase({super.key});

  @override
  Widget build(BuildContext context) {
    final doctor = DoctorCardData(
      id: 'doctor-001',
      name: 'Dr. Sarah Johnson',
      specialization: 'Cardiologist',
      clinicName: 'MedCare Clinic',
      yearsExperience: 12,
      rating: 4.9,
      reviewCount: 128,
    );

    return Scaffold(
      body: Center(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(16),
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 400),
            child: DoctorCard(
              doctor: doctor,
              onSelect: () {
                debugPrint('Doctor selected: ${doctor.name}');
              },
            ),
          ),
        ),
      ),
    );
  }
}
