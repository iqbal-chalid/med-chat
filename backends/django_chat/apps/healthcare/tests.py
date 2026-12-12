from datetime import date, time
from decimal import Decimal

from django.test import TestCase

from apps.accounts.models import Account

from .models import (
    Appointment,
    Department,
    Doctor,
    DoctorAssignment,
    DoctorSchedule,
    FacilityOperatingHours,
    HealthcareFacility,
    MedicalSpecialty,
)
from .services import get_available_doctors, get_facility_operating_hours


class DoctorAvailabilityTests(TestCase):

    def setUp(self):
        self.test_date = date(2026, 12, 2)  # Wednesday

        self.account = Account.objects.create()

        self.facility = HealthcareFacility.objects.create(
            name="RS Test Medika",
            facility_type=HealthcareFacility.FacilityType.HOSPITAL,
            city="Tangerang",
            is_active=True,
        )

        self.department = Department.objects.create(
            facility=self.facility,
            name="General Practice",
            is_active=True,
        )

        self.specialty = MedicalSpecialty.objects.create(
            name="General Practitioner",
            code="general-practitioner",
        )

        self.doctor = Doctor.objects.create(
            full_name="Andi Pratama",
            professional_title="Dr.",
            is_active=True,
        )

        self.assignment = DoctorAssignment.objects.create(
            doctor=self.doctor,
            facility=self.facility,
            department=self.department,
            specialty=self.specialty,
            position_title="General Practitioner",
            consultation_fee=Decimal("150000.00"),
            effective_from=date(2026, 1, 1),
            is_active=True,
        )

        self.schedule = DoctorSchedule.objects.create(
            assignment=self.assignment,
            weekday=self.test_date.weekday(),
            session_name="Morning",
            start_time=time(8, 0),
            end_time=time(12, 0),
            effective_from=date(2026, 1, 1),
            is_active=True,
        )

    def create_appointment(self, start_time, end_time, status=None):
        return Appointment.objects.create(
            account=self.account,
            assignment=self.assignment,
            appointment_date=self.test_date,
            start_time=start_time,
            end_time=end_time,
            consultation_fee=Decimal("150000.00"),
            status=status or Appointment.Status.CONFIRMED,
        )

    def test_finds_doctor_by_general_practitioner_specialty(self):
        results = get_available_doctors(
            scheduled_date=self.test_date,
            specialty="General Practitioner",
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(
            results[0]["doctor_name"],
            str(self.doctor),
        )
        self.assertEqual(
            results[0]["specialty"],
            "General Practitioner",
        )
        self.assertEqual(
            results[0]["specialty_code"],
            "general-practitioner",
        )

    def test_finds_doctor_using_gp_alias(self):
        results = get_available_doctors(
            scheduled_date=self.test_date,
            specialty="GP",
        )

        self.assertEqual(len(results), 1)

    def test_returns_full_working_hours_when_no_appointments(self):
        results = get_available_doctors(
            scheduled_date=self.test_date,
            specialty="GP",
        )

        intervals = results[0]["available_intervals"]

        self.assertEqual(
            intervals,
            [
                {
                    "start_time": time(8, 0),
                    "end_time": time(12, 0),
                }
            ],
        )

    def test_excludes_confirmed_appointment_from_availability(self):
        self.create_appointment(
            start_time=time(9, 0),
            end_time=time(10, 0),
        )

        results = get_available_doctors(
            scheduled_date=self.test_date,
            specialty="GP",
        )

        intervals = results[0]["available_intervals"]

        self.assertEqual(
            intervals,
            [
                {
                    "start_time": time(8, 0),
                    "end_time": time(9, 0),
                },
                {
                    "start_time": time(10, 0),
                    "end_time": time(12, 0),
                },
            ],
        )

    def test_excludes_fully_booked_doctor(self):
        self.create_appointment(
            start_time=time(8, 0),
            end_time=time(12, 0),
        )

        results = get_available_doctors(
            scheduled_date=self.test_date,
            specialty="GP",
        )

        self.assertEqual(results, [])

    def test_cancelled_appointment_does_not_block_availability(self):
        self.create_appointment(
            start_time=time(9, 0),
            end_time=time(10, 0),
            status=Appointment.Status.CANCELLED,
        )

        results = get_available_doctors(
            scheduled_date=self.test_date,
            specialty="GP",
        )

        self.assertEqual(len(results), 1)

        self.assertEqual(
            results[0]["available_intervals"],
            [
                {
                    "start_time": time(8, 0),
                    "end_time": time(12, 0),
                }
            ],
        )

    def test_does_not_return_doctor_on_wrong_weekday(self):
        another_date = date(2026, 12, 3)  # Thursday

        results = get_available_doctors(
            scheduled_date=another_date,
            specialty="GP",
        )

        self.assertEqual(results, [])

    def test_does_not_return_inactive_doctor(self):
        self.doctor.is_active = False
        self.doctor.save()

        results = get_available_doctors(
            scheduled_date=self.test_date,
            specialty="GP",
        )

        self.assertEqual(results, [])

    def test_can_filter_by_facility(self):
        results = get_available_doctors(
            scheduled_date=self.test_date,
            specialty="GP",
            facility_id=-1,
        )

        self.assertEqual(results, [])

    def test_rejects_empty_specialty(self):
        with self.assertRaises(ValueError):
            get_available_doctors(
                scheduled_date=self.test_date,
                specialty="",
            )


class FacilityOperatingHoursTests(TestCase):
    def setUp(self):
        self.facility = HealthcareFacility.objects.create(
            name="Klinik Sehat",
            facility_type=HealthcareFacility.FacilityType.CLINIC,
            is_active=True,
        )

    def test_returns_facility_weekly_operating_hours(self):
        FacilityOperatingHours.objects.create(
            facility=self.facility,
            weekday=FacilityOperatingHours.Weekday.MONDAY,
            opens_at=time(8, 0),
            closes_at=time(17, 0),
        )

        result = get_facility_operating_hours()

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["facility_name"], "Klinik Sehat")
        self.assertEqual(result[0]["opens_at"], time(8, 0))
        self.assertEqual(result[0]["closes_at"], time(17, 0))
        self.assertFalse(result[0]["is_closed"])

    def test_returns_explicit_closed_day(self):
        FacilityOperatingHours.objects.create(
            facility=self.facility,
            weekday=FacilityOperatingHours.Weekday.SUNDAY,
            is_closed=True,
        )

        result = get_facility_operating_hours(facility_id=self.facility.pk)

        self.assertEqual(len(result), 1)
        self.assertTrue(result[0]["is_closed"])

    def test_filters_by_facility(self):
        another_facility = HealthcareFacility.objects.create(
            name="Klinik Lain",
            facility_type=HealthcareFacility.FacilityType.CLINIC,
            is_active=True,
        )
        FacilityOperatingHours.objects.create(
            facility=self.facility,
            weekday=FacilityOperatingHours.Weekday.MONDAY,
            opens_at=time(8, 0),
            closes_at=time(17, 0),
        )
        FacilityOperatingHours.objects.create(
            facility=another_facility,
            weekday=FacilityOperatingHours.Weekday.MONDAY,
            opens_at=time(9, 0),
            closes_at=time(18, 0),
        )

        result = get_facility_operating_hours(facility_id=self.facility.pk)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["facility_name"], "Klinik Sehat")
