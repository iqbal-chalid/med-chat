from datetime import date, time

from django.db.models import Q
from django.utils import timezone

from .models import (
    Appointment,
    DoctorAssignment,
    DoctorSchedule,
    FacilityOperatingHours,
    HealthcareFacility,
)

SPECIALTY_ALIASES = {
    "gp": ("General Practice", "General Practitioner"),
    "general practitioner": ("General Practice", "General Practitioner"),
    "general practice": ("General Practice", "General Practitioner"),
    "dokter umum": ("General Practice", "General Practitioner"),
}


def _specialty_query(specialty: str) -> Q:
    """
    Build a query matching standardized medical specialties
    and common terminology.
    """

    normalized = specialty.strip().lower()
    terms = SPECIALTY_ALIASES.get(normalized, (specialty.strip(),))

    query = Q()

    for term in terms:
        query |= (
            Q(specialty__name__icontains=term)
            | Q(specialty__code__icontains=term)
            | Q(position_title__icontains=term)
            | Q(department__name__icontains=term)
        )

    return query


def _get_free_intervals(
    session_start: time,
    session_end: time,
    appointments: list[Appointment],
) -> list[dict]:
    """
    Subtract confirmed appointments from a doctor's working session.

    Returns the remaining free time intervals.
    """

    booked_intervals = sorted(
        [
            (appointment.start_time, appointment.end_time)
            for appointment in appointments
            if (
                appointment.start_time < session_end
                and appointment.end_time > session_start
            )
        ],
        key=lambda interval: interval[0],
    )

    free_intervals = []
    cursor = session_start

    for booked_start, booked_end in booked_intervals:
        if booked_start > cursor:
            free_intervals.append(
                {
                    "start_time": cursor,
                    "end_time": booked_start,
                }
            )

        if booked_end > cursor:
            cursor = booked_end

    if cursor < session_end:
        free_intervals.append(
            {
                "start_time": cursor,
                "end_time": session_end,
            }
        )

    return free_intervals


def get_facilities_for_specialty(specialty: str) -> list[dict]:
    """Return active facilities with current or upcoming assignments for a specialty."""
    if not specialty or not specialty.strip():
        return []

    today = timezone.localdate()
    assignments = (
        DoctorAssignment.objects.filter(
            _specialty_query(specialty),
            is_active=True,
            doctor__is_active=True,
            facility__is_active=True,
        )
        .filter(Q(effective_to__isnull=True) | Q(effective_to__gte=today))
        .values("facility_id", "facility__name")
        .distinct()
        .order_by("facility__name")
    )
    return [
        {
            "facility_id": item["facility_id"],
            "facility_name": item["facility__name"],
        }
        for item in assignments
    ]


def get_available_doctors(
    scheduled_date: date,
    specialty: str,
    facility_id: int | None = None,
) -> list[dict]:
    """
    Find doctors with remaining free time on a given date.

    A doctor is considered available when:
    - The doctor and facility are active.
    - The assignment is active on the requested date.
    - The specialty matches.
    - A working schedule exists for that weekday and date.
    - At least one free interval remains after confirmed appointments.

    This function returns free time intervals, not fixed appointment slots.
    """

    if not specialty or not specialty.strip():
        raise ValueError("A specialty is required.")

    assignments = (
        DoctorAssignment.objects.select_related(
            "doctor",
            "facility",
            "department",
            "specialty",
        )
        .filter(
            _specialty_query(specialty),
            is_active=True,
            doctor__is_active=True,
            facility__is_active=True,
            effective_from__lte=scheduled_date,
        )
        .filter(Q(effective_to__isnull=True) | Q(effective_to__gte=scheduled_date))
    )

    if facility_id is not None:
        assignments = assignments.filter(facility_id=facility_id)

    assignments = assignments.order_by(
        "doctor__full_name",
        "facility__name",
    )

    results = []

    for assignment in assignments:
        if assignment.department_id and not assignment.department.is_active:
            continue

        schedules = (
            DoctorSchedule.objects.filter(
                assignment=assignment,
                weekday=scheduled_date.weekday(),
                is_active=True,
                effective_from__lte=scheduled_date,
            )
            .filter(Q(effective_to__isnull=True) | Q(effective_to__gte=scheduled_date))
            .order_by("start_time")
        )

        appointments = list(
            Appointment.objects.filter(
                assignment=assignment,
                appointment_date=scheduled_date,
                status=Appointment.Status.CONFIRMED,
            ).order_by("start_time")
        )

        for schedule in schedules:
            free_intervals = _get_free_intervals(
                schedule.start_time,
                schedule.end_time,
                appointments,
            )

            if not free_intervals:
                continue

            results.append(
                {
                    "doctor_id": assignment.doctor_id,
                    "doctor_name": str(assignment.doctor),
                    "doctor_photo_url": assignment.doctor.photo_url or None,
                    "facility_id": assignment.facility_id,
                    "facility_name": assignment.facility.name,
                    "facility_timezone": assignment.facility.timezone,
                    "department": (
                        assignment.department.name if assignment.department_id else None
                    ),
                    "specialty": (
                        assignment.specialty.name if assignment.specialty_id else None
                    ),
                    "specialty_code": (
                        assignment.specialty.code if assignment.specialty_id else None
                    ),
                    "position_title": assignment.position_title,
                    "consultation_fee": assignment.consultation_fee,
                    "date": scheduled_date,
                    "session_name": schedule.session_name,
                    "working_hours": {
                        "start_time": schedule.start_time,
                        "end_time": schedule.end_time,
                    },
                    "available_intervals": free_intervals,
                }
            )

    return results



def get_facility_operating_hours(facility_id: int | None = None) -> list[dict]:
    """Return configured weekly opening hours for active facilities."""

    facilities = HealthcareFacility.objects.filter(is_active=True)
    if facility_id is not None:
        facilities = facilities.filter(pk=facility_id)

    hours = (
        FacilityOperatingHours.objects.select_related("facility")
        .filter(facility__in=facilities)
        .order_by("facility__name", "weekday")
    )

    return [
        {
            "facility_id": item.facility_id,
            "facility_name": item.facility.name,
            "weekday": item.get_weekday_display(),
            "weekday_number": item.weekday,
            "is_closed": item.is_closed,
            "opens_at": item.opens_at,
            "closes_at": item.closes_at,
            "notes": item.notes,
        }
        for item in hours
    ]
