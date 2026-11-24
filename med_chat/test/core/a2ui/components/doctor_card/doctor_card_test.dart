import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:med_chat/core/a2ui/components/doctor_card/doctor_card.dart';
import 'package:med_chat/core/a2ui/components/doctor_card/doctor_card_data.dart';
import 'package:med_chat/core/theme/app_theme.dart';

void main() {
  const doctor = DoctorCardData(
    id: 'doctor-001',
    name: 'Dr. Sarah Johnson',
    specialization: 'Cardiologist',
    clinicName: 'MedCare Clinic',
    yearsExperience: 12,
    rating: 4.8,
    reviewCount: 120,
  );

  testWidgets('displays doctor information', (tester) async {
    await tester.pumpWidget(
      MaterialApp(
        theme: AppTheme.light,
        home: const Scaffold(
          body: DoctorCard(doctor: doctor, onSelect: _emptyCallback),
        ),
      ),
    );

    expect(find.text('Dr. Sarah Johnson'), findsOneWidget);
    expect(find.text('Cardiologist'), findsOneWidget);
    expect(find.text('MedCare Clinic'), findsOneWidget);
    expect(find.text('12 years experience'), findsOneWidget);
    expect(find.text('4.8'), findsOneWidget);
    expect(find.text('Select Doctor'), findsOneWidget);
  });

  testWidgets('calls onSelect when button is tapped', (tester) async {
    var selected = false;

    await tester.pumpWidget(
      MaterialApp(
        theme: AppTheme.light,
        home: Scaffold(
          body: DoctorCard(doctor: doctor, onSelect: () => selected = true),
        ),
      ),
    );

    await tester.tap(find.text('Select Doctor'));

    expect(selected, isTrue);
  });
}

void _emptyCallback() {}
