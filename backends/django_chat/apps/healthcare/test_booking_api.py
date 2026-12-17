from datetime import date, time, timedelta
from decimal import Decimal
import uuid

from django.test import override_settings
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from apps.accounts.models import Account
from .models import (
    Appointment, Department, Doctor, DoctorAssignment, DoctorSchedule,
    HealthcareFacility, MedicalSpecialty,
)


@override_settings(HEALTHCARE_APPOINTMENT_DURATION_MINUTES=30)
class AppointmentBookingApiTests(APITestCase):
    def setUp(self):
        self.account = Account.objects.create()
        token = AccessToken()
        token["account_id"] = str(self.account.pk)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

        self.appointment_date = date.today() + timedelta(days=7)
        self.facility = HealthcareFacility.objects.create(name="Test Clinic", city="Jakarta")
        self.department = Department.objects.create(facility=self.facility, name="General Practice")
        self.specialty = MedicalSpecialty.objects.create(name="General Practitioner", code="general-practitioner")
        self.doctor = Doctor.objects.create(full_name="Test Doctor", professional_title="Dr.")
        self.assignment = DoctorAssignment.objects.create(
            doctor=self.doctor,
            facility=self.facility,
            department=self.department,
            specialty=self.specialty,
            consultation_fee=Decimal("150000.00"),
            effective_from=date.today() - timedelta(days=30),
        )
        DoctorSchedule.objects.create(
            assignment=self.assignment,
            weekday=self.appointment_date.weekday(),
            session_name="Morning",
            start_time=time(8, 0),
            end_time=time(10, 0),
            effective_from=date.today() - timedelta(days=30),
        )

    def test_booking_ui_returns_versioned_allowlisted_components(self):
        response = self.client.get("/api/healthcare/booking-ui/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["protocol_version"], "1.0")
        self.assertEqual(
            [component["type"] for component in response.data["components"]],
            [
                "specialty_picker",
                "appointment_date_picker",
                "doctor_picker",
                "time_slot_picker",
                "booking_summary",
                "confirm_booking_button",
            ],
        )

    def test_availability_returns_fixed_duration_slots(self):
        response = self.client.get("/api/healthcare/availability/", {
            "assignment_id": self.assignment.pk,
            "date": self.appointment_date.isoformat(),
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["appointment_duration_minutes"], 30)
        self.assertEqual([slot["start_time"] for slot in response.data["slots"]], ["08:00", "08:30", "09:00", "09:30"])

    def test_booking_is_persisted_and_idempotent(self):
        booking_key = str(uuid.uuid4())
        payload = {
            "assignment_id": self.assignment.pk,
            "appointment_date": self.appointment_date.isoformat(),
            "start_time": "08:00",
            "booking_key": booking_key,
            "reason": "General checkup",
        }
        first = self.client.post("/api/healthcare/appointments/", payload, format="json")
        second = self.client.post("/api/healthcare/appointments/", payload, format="json")
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(first.data["id"], second.data["id"])
        self.assertEqual(Appointment.objects.filter(account=self.account).count(), 1)

    def test_overlapping_slot_is_not_bookable(self):
        Appointment.objects.create(
            account=self.account,
            assignment=self.assignment,
            appointment_date=self.appointment_date,
            start_time=time(8, 0),
            end_time=time(8, 30),
            consultation_fee=Decimal("150000.00"),
        )
        response = self.client.get("/api/healthcare/availability/", {
            "assignment_id": self.assignment.pk,
            "date": self.appointment_date.isoformat(),
        })
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("08:00", [slot["start_time"] for slot in response.data["slots"]])


    def test_booking_at_another_facility_blocks_overlapping_doctor_slot(self):
        second_facility = HealthcareFacility.objects.create(name="Second Clinic", city="Jakarta")
        second_department = Department.objects.create(facility=second_facility, name="General Practice")
        second_assignment = DoctorAssignment.objects.create(
            doctor=self.doctor,
            facility=second_facility,
            department=second_department,
            specialty=self.specialty,
            consultation_fee=Decimal("150000.00"),
            effective_from=date.today() - timedelta(days=30),
        )
        DoctorSchedule.objects.create(
            assignment=second_assignment,
            weekday=self.appointment_date.weekday(),
            session_name="Morning",
            start_time=time(8, 0),
            end_time=time(10, 0),
            effective_from=date.today() - timedelta(days=30),
        )
        Appointment.objects.create(
            account=self.account,
            assignment=second_assignment,
            appointment_date=self.appointment_date,
            start_time=time(8, 0),
            end_time=time(8, 30),
            consultation_fee=Decimal("150000.00"),
        )
        response = self.client.get("/api/healthcare/availability/", {
            "assignment_id": self.assignment.pk,
            "date": self.appointment_date.isoformat(),
        })
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("08:00", [slot["start_time"] for slot in response.data["slots"]])

    def test_cancel_appointment_is_account_scoped(self):
        appointment = Appointment.objects.create(
            account=self.account,
            assignment=self.assignment,
            appointment_date=self.appointment_date,
            start_time=time(8, 0),
            end_time=time(8, 30),
            consultation_fee=Decimal("150000.00"),
        )
        response = self.client.post(f"/api/healthcare/appointments/{appointment.pk}/cancel/", {}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], Appointment.Status.CANCELLED)
