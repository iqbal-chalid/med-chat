import uuid
from datetime import datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q, Max
from django.utils import timezone

from .models import Appointment, Doctor, DoctorAssignment, DoctorSchedule


def appointment_duration():
    """Retained for compatibility with older clients/configuration."""
    minutes = int(getattr(settings, "HEALTHCARE_APPOINTMENT_DURATION_MINUTES", 30))
    if minutes <= 0:
        raise ValueError("HEALTHCARE_APPOINTMENT_DURATION_MINUTES must be positive.")
    return timedelta(minutes=minutes)


def _active_schedules(assignment, appointment_date):
    return DoctorSchedule.objects.filter(
        assignment=assignment,
        weekday=appointment_date.weekday(),
        is_active=True,
        effective_from__lte=appointment_date,
    ).filter(Q(effective_to__isnull=True) | Q(effective_to__gte=appointment_date)).order_by("start_time")


def get_bookable_slots(assignment_id, appointment_date):
    """Return selectable practice sessions, not individual 30-minute slots."""
    assignment = DoctorAssignment.objects.select_related(
        "doctor", "facility", "specialty", "department"
    ).filter(
        pk=assignment_id,
        is_active=True,
        doctor__is_active=True,
        facility__is_active=True,
        specialty__is_active=True,
        effective_from__lte=appointment_date,
    ).filter(Q(effective_to__isnull=True) | Q(effective_to__gte=appointment_date)).first()

    if assignment is None:
        return None
    if assignment.department_id and not assignment.department.is_active:
        return None

    now = timezone.localtime(timezone.now(), ZoneInfo(assignment.facility.timezone))
    if appointment_date < now.date():
        return {"assignment": assignment, "slots": []}

    # A doctor cannot be booked at two different facilities during overlapping
    # sessions. Multiple patients may, however, join the same session at the
    # same assignment and receive different queue numbers.
    other_assignment_bookings = list(Appointment.objects.filter(
        assignment__doctor_id=assignment.doctor_id,
        appointment_date=appointment_date,
        status=Appointment.Status.CONFIRMED,
    ).exclude(assignment_id=assignment.pk).values_list("start_time", "end_time"))

    sessions = []
    for schedule in _active_schedules(assignment, appointment_date):
        if appointment_date == now.date() and schedule.start_time <= now.time():
            continue
        overlaps_other_facility = any(
            schedule.start_time < booked_end and schedule.end_time > booked_start
            for booked_start, booked_end in other_assignment_bookings
        )
        if not overlaps_other_facility:
            sessions.append({
                "start_time": schedule.start_time,
                "end_time": schedule.end_time,
                "session_name": schedule.session_name,
            })

    return {"assignment": assignment, "slots": sessions}


@transaction.atomic
def create_appointment(*, account, assignment_id, appointment_date, start_time, booking_key, reason="", patient_notes=""):
    """Join a shared doctor practice session and assign a queue number."""
    existing = Appointment.objects.filter(account=account, booking_key=booking_key).first()
    if existing:
        return existing, False

    try:
        initial_assignment = DoctorAssignment.objects.only("doctor_id").get(pk=assignment_id)
        # Serialize queue allocation for all assignments belonging to this doctor.
        Doctor.objects.select_for_update().get(pk=initial_assignment.doctor_id)
        assignment = DoctorAssignment.objects.select_for_update().select_related(
            "doctor", "facility", "specialty", "department"
        ).get(pk=assignment_id)
    except (DoctorAssignment.DoesNotExist, Doctor.DoesNotExist):
        raise ValidationError("The selected doctor is no longer available.")

    existing = Appointment.objects.filter(account=account, booking_key=booking_key).first()
    if existing:
        return existing, False

    availability = get_bookable_slots(assignment.pk, appointment_date)
    if availability is None:
        raise ValidationError("The selected doctor or schedule is no longer active.")

    selected = next(
        (session for session in availability["slots"] if session["start_time"] == start_time),
        None,
    )
    if selected is None:
        raise ValidationError("This practice session is no longer available. Please choose another session.")

    session_bookings = Appointment.objects.filter(
        assignment=assignment,
        appointment_date=appointment_date,
        start_time=selected["start_time"],
        end_time=selected["end_time"],
    )
    next_queue_number = (session_bookings.aggregate(value=Max("queue_number"))["value"] or 0) + 1
    fee = assignment.consultation_fee if assignment.consultation_fee is not None else Decimal("0.00")
    booking_number = (
        f"RSV-{appointment_date:%Y%m%d}-{uuid.uuid4().hex[:8].upper()}"
    )
    appointment = Appointment(
        account=account,
        assignment=assignment,
        appointment_date=appointment_date,
        start_time=selected["start_time"],
        end_time=selected["end_time"],
        consultation_fee=fee,
        status=Appointment.Status.CONFIRMED,
        booking_key=booking_key,
        booking_number=booking_number,
        queue_number=next_queue_number,
        reason=reason,
        patient_notes=patient_notes,
    )
    appointment.full_clean(exclude=["booking_key"])
    appointment.save()
    return appointment, True


@transaction.atomic
def cancel_appointment(*, account, appointment_id, reason=""):
    appointment = Appointment.objects.select_for_update().filter(
        pk=appointment_id, account=account
    ).first()
    if appointment is None:
        return None
    if appointment.status != Appointment.Status.CONFIRMED:
        raise ValidationError("Only confirmed appointments can be cancelled.")
    appointment.status = Appointment.Status.CANCELLED
    appointment.cancellation_reason = reason
    appointment.save(update_fields=["status", "cancellation_reason", "updated_at"])
    return appointment
