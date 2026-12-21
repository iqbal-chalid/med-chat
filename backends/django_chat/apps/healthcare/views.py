from datetime import date

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Q
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .booking_services import (
    appointment_duration,
    cancel_appointment,
    create_appointment,
    get_bookable_slots,
)
from .booking_serializers import (
    AppointmentCreateSerializer,
    AppointmentSerializer,
    DoctorAssignmentSerializer,
    SpecialtySerializer,
)
from .models import DoctorAssignment, MedicalSpecialty


class AppointmentBookingUiView(APIView):
    """Return the allowlisted declarative component description for booking."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({
            "protocol_version": "1.0",
            "workflow": "healthcare.appointment_booking",
            "components": [
                {"id": "specialty", "type": "specialty_picker", "props": {"label": "Medical specialty"}},
                {"id": "date", "type": "appointment_date_picker", "props": {"label": "Appointment date"}},
                {"id": "doctor", "type": "doctor_picker", "props": {}},
                {"id": "time", "type": "time_slot_picker", "props": {}},
                {"id": "summary", "type": "booking_summary", "props": {}},
                {"id": "confirm", "type": "confirm_booking_button", "props": {"label": "Confirm appointment"}},
            ],
        })


class SpecialtyListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        specialties = MedicalSpecialty.objects.filter(
            is_active=True,
            doctor_assignments__is_active=True,
            doctor_assignments__doctor__is_active=True,
            doctor_assignments__facility__is_active=True,
        ).distinct().order_by("name")
        return Response(SpecialtySerializer(specialties, many=True).data)


class DoctorAssignmentListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        specialty_id = request.query_params.get("specialty_id")
        scheduled_date = request.query_params.get("date")
        facility_id = request.query_params.get("facility_id")
        if not specialty_id or not scheduled_date:
            raise ValidationError({"detail": "specialty_id and date are required."})
        try:
            requested_date = date.fromisoformat(scheduled_date)
            specialty_id = int(specialty_id)
            facility_id = int(facility_id) if facility_id else None
        except (ValueError, TypeError):
            raise ValidationError({"detail": "Invalid specialty_id, facility_id, or date."})
        if requested_date < timezone.localdate():
            raise ValidationError({"date": "Appointment date cannot be in the past."})

        assignments = DoctorAssignment.objects.select_related(
            "doctor", "facility", "specialty"
        ).filter(
            specialty_id=specialty_id,
            is_active=True,
            doctor__is_active=True,
            facility__is_active=True,
            specialty__is_active=True,
            effective_from__lte=requested_date,
        ).filter(Q(effective_to__isnull=True) | Q(effective_to__gte=requested_date))
        if facility_id:
            assignments = assignments.filter(facility_id=facility_id)

        available = []
        for assignment in assignments.order_by("doctor__full_name", "facility__name"):
            result = get_bookable_slots(assignment.pk, requested_date)
            if result and result["slots"]:
                available.append(assignment)
        return Response(DoctorAssignmentSerializer(available, many=True, context={"request": request}).data)


class AppointmentAvailabilityView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        assignment_id = request.query_params.get("assignment_id")
        scheduled_date = request.query_params.get("date")
        if not assignment_id or not scheduled_date:
            raise ValidationError({"detail": "assignment_id and date are required."})
        try:
            requested_date = date.fromisoformat(scheduled_date)
            assignment_id = int(assignment_id)
        except ValueError:
            raise ValidationError({"detail": "Invalid assignment_id or date."})
        if requested_date < timezone.localdate():
            raise ValidationError({"date": "Appointment date cannot be in the past."})

        result = get_bookable_slots(assignment_id, requested_date)
        if result is None:
            raise ValidationError({"detail": "Doctor assignment not found or inactive."})
        return Response({
            "booking_mode": "practice_session_queue",
            "assignment": DoctorAssignmentSerializer(result["assignment"], context={"request": request}).data,
            "date": requested_date,
            "sessions": [
                {
                    "start_time": session["start_time"].strftime("%H:%M"),
                    "end_time": session["end_time"].strftime("%H:%M"),
                    "session_name": session.get("session_name", ""),
                }
                for session in result["slots"]
            ],
        })


class AppointmentListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        appointments = Appointment.objects.filter(account=request.user).select_related(
            "assignment__doctor", "assignment__facility", "assignment__specialty"
        ).order_by("appointment_date", "start_time")
        status_filter = request.query_params.get("status")
        if status_filter:
            appointments = appointments.filter(status=status_filter.upper())
        return Response(AppointmentSerializer(appointments, many=True).data)

    def post(self, request):
        serializer = AppointmentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        values = serializer.validated_data
        if values["appointment_date"] < timezone.localdate():
            raise ValidationError({"appointment_date": "Appointment date cannot be in the past."})
        try:
            appointment, created = create_appointment(
                account=request.user,
                assignment_id=values["assignment_id"],
                appointment_date=values["appointment_date"],
                start_time=values["start_time"],
                booking_key=values["booking_key"],
                reason=values.get("reason", ""),
                patient_notes=values.get("patient_notes", ""),
            )
        except DjangoValidationError as exc:
            detail = exc.message_dict if hasattr(exc, "message_dict") else exc.messages
            raise ValidationError(detail)
        data = AppointmentSerializer(appointment).data
        return Response(data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


class AppointmentCancelView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, appointment_id):
        reason = request.data.get("reason", "")
        if not isinstance(reason, str) or len(reason) > 255:
            raise ValidationError({"reason": "Reason must be text up to 255 characters."})
        try:
            appointment = cancel_appointment(
                account=request.user,
                appointment_id=appointment_id,
                reason=reason,
            )
        except DjangoValidationError as exc:
            detail = exc.message_dict if hasattr(exc, "message_dict") else exc.messages
            raise ValidationError(detail)
        if appointment is None:
            return Response({"detail": "Appointment not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(AppointmentSerializer(appointment).data)
