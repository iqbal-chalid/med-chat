from datetime import datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone

from .models import Appointment, Doctor, DoctorAssignment, DoctorSchedule


def appointment_duration():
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
    """Return fixed-duration starts that fit wholly inside an active schedule."""
    duration = appointment_duration()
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

    now = timezone.localtime(timezone.now(), timezone=ZoneInfo(assignment.facility.timezone))
    if appointment_date < now.date():
        return {"assignment": assignment, "slots": []}

    # A doctor may have more than one facility assignment. Avoid offering
    # overlapping time at another facility for the same doctor.
    booked = list(Appointment.objects.filter(
        assignment__doctor_id=assignment.doctor_id,
        appointment_date=appointment_date,
        status=Appointment.Status.CONFIRMED,
    ).values_list("start_time", "end_time"))

    slots = []
    for schedule in _active_schedules(assignment, appointment_date):
        cursor = datetime.combine(appointment_date, schedule.start_time)
        session_end = datetime.combine(appointment_date, schedule.end_time)
        while cursor + duration <= session_end:
            slot_start = cursor.time()
            slot_end = (cursor + duration).time()
            overlaps = any(slot_start < booked_end and slot_end > booked_start for booked_start, booked_end in booked)
            if not overlaps:
                if appointment_date != now.date() or slot_start > now.time():
                    slots.append({"start_time": slot_start, "end_time": slot_end})
            cursor += duration

    return {"assignment": assignment, "slots": slots}


@transaction.atomic
def create_appointment(*, account, assignment_id, appointment_date, start_time, booking_key, reason="", patient_notes=""):
    """Create a confirmed appointment after locking the doctor and revalidating the slot."""
    existing = Appointment.objects.filter(account=account, booking_key=booking_key).first()
    if existing:
        return existing, False

    try:
        initial_assignment = DoctorAssignment.objects.only("doctor_id").get(pk=assignment_id)
        # Lock the doctor, not only one assignment: a doctor can work at several
        # facilities, and bookings across those assignments must serialize too.
        Doctor.objects.select_for_update().get(pk=initial_assignment.doctor_id)
        assignment = DoctorAssignment.objects.select_for_update().select_related(
            "doctor", "facility", "specialty", "department"
        ).get(pk=assignment_id)
    except (DoctorAssignment.DoesNotExist, Doctor.DoesNotExist):
        raise ValidationError("The selected doctor is no longer available.")

    # Recheck after acquiring the doctor lock so concurrent retries with the
    # same client key return the already-created appointment.
    existing = Appointment.objects.filter(account=account, booking_key=booking_key).first()
    if existing:
        return existing, False

    availability = get_bookable_slots(assignment.pk, appointment_date)
    if availability is None:
        raise ValidationError("The selected doctor or schedule is no longer active.")

    selected = next((slot for slot in availability["slots"] if slot["start_time"] == start_time), None)
    if selected is None:
        raise ValidationError("This appointment slot is no longer available. Please choose another time.")

    fee = assignment.consultation_fee if assignment.consultation_fee is not None else Decimal("0.00")
    appointment = Appointment(
        account=account,
        assignment=assignment,
        appointment_date=appointment_date,
        start_time=selected["start_time"],
        end_time=selected["end_time"],
        consultation_fee=fee,
        status=Appointment.Status.CONFIRMED,
        booking_key=booking_key,
        reason=reason,
        patient_notes=patient_notes,
    )
    appointment.full_clean(exclude=["booking_key"])
    try:
        with transaction.atomic():
            appointment.save()
    except IntegrityError:
        # The doctor row lock serializes this path on PostgreSQL. This
        # fallback also handles a uniqueness collision from a concurrent retry.
        existing = Appointment.objects.filter(account=account, booking_key=booking_key).first()
        if existing:
            return existing, False
        raise ValidationError("This appointment slot has just been booked. Please select another time.")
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
