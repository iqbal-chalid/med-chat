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

    def test_availability_returns_practice_sessions(self):
        response = self.client.get("/api/healthcare/availability/", {
            "assignment_id": self.assignment.pk,
            "date": self.appointment_date.isoformat(),
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["booking_mode"], "practice_session_queue")
        self.assertEqual(
            response.data["sessions"],
            [{"start_time": "08:00", "end_time": "10:00", "session_name": "Morning"}],
        )

    def test_same_doctor_can_offer_two_distinct_ranges_on_one_day(self):
        DoctorSchedule.objects.create(
            assignment=self.assignment,
            weekday=self.appointment_date.weekday(),
            session_name="Evening",
            start_time=time(16, 0),
            end_time=time(19, 0),
            effective_from=date.today() - timedelta(days=30),
        )
        response = self.client.get("/api/healthcare/availability/", {
            "assignment_id": self.assignment.pk,
            "date": self.appointment_date.isoformat(),
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [(item["start_time"], item["end_time"]) for item in response.data["sessions"]],
            [("08:00", "10:00"), ("16:00", "19:00")],
        )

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
        self.assertEqual(first.data["queue_number"], 1)
        self.assertTrue(first.data["booking_number"].startswith("RSV-"))
        self.assertEqual(Appointment.objects.filter(account=self.account).count(), 1)

    def test_existing_patient_does_not_block_shared_practice_session(self):
        Appointment.objects.create(
            account=self.account,
            assignment=self.assignment,
            appointment_date=self.appointment_date,
            start_time=time(8, 0),
            end_time=time(10, 0),
            consultation_fee=Decimal("150000.00"),
        )
        response = self.client.get("/api/healthcare/availability/", {
            "assignment_id": self.assignment.pk,
            "date": self.appointment_date.isoformat(),
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["sessions"][0]["start_time"], "08:00")

    def test_multiple_patients_join_same_session_with_separate_queue_numbers(self):
        first_payload = {
            "assignment_id": self.assignment.pk,
            "appointment_date": self.appointment_date.isoformat(),
            "start_time": "08:00",
            "booking_key": str(uuid.uuid4()),
        }
        second_payload = {**first_payload, "booking_key": str(uuid.uuid4())}
        first = self.client.post("/api/healthcare/appointments/", first_payload, format="json")
        second = self.client.post("/api/healthcare/appointments/", second_payload, format="json")
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 201)
        self.assertEqual(first.data["start_time"], second.data["start_time"])
        self.assertEqual(first.data["end_time"], second.data["end_time"])
        self.assertEqual(first.data["queue_number"], 1)
        self.assertEqual(second.data["queue_number"], 2)
        self.assertNotEqual(first.data["booking_number"], second.data["booking_number"])


    def test_booking_at_another_facility_blocks_overlapping_doctor_session(self):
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
        self.assertNotIn("08:00", [slot["start_time"] for slot in response.data["sessions"]])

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
