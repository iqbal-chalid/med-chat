from datetime import datetime
from zoneinfo import ZoneInfo

from django.utils import timezone
from rest_framework import serializers

from .models import Appointment, DoctorAssignment, MedicalSpecialty


class SpecialtySerializer(serializers.ModelSerializer):
    class Meta:
        model = MedicalSpecialty
        fields = ["id", "name", "code", "description"]


class DoctorAssignmentSerializer(serializers.ModelSerializer):
    doctor_name = serializers.SerializerMethodField()
    doctor_photo_url = serializers.SerializerMethodField()
    facility_name = serializers.CharField(source="facility.name", read_only=True)
    facility_city = serializers.CharField(source="facility.city", read_only=True)
    specialty_name = serializers.CharField(source="specialty.name", read_only=True)
    consultation_fee = serializers.DecimalField(max_digits=12, decimal_places=2, allow_null=True)

    class Meta:
        model = DoctorAssignment
        fields = [
            "id", "doctor_name", "doctor_photo_url", "facility_name", "facility_city",
            "specialty_name", "position_title", "consultation_fee",
        ]

    def get_doctor_name(self, obj):
        return str(obj.doctor)

    def get_doctor_photo_url(self, obj):
        doctor = obj.doctor
        if doctor.photo:
            url = doctor.photo.url
        else:
            url = doctor.photo_url
        request = self.context.get("request")
        return request.build_absolute_uri(url) if request and url and url.startswith("/") else url or None


class AppointmentCreateSerializer(serializers.Serializer):
    assignment_id = serializers.IntegerField(min_value=1)
    appointment_date = serializers.DateField()
    start_time = serializers.TimeField()
    booking_key = serializers.UUIDField()
    reason = serializers.CharField(max_length=255, required=False, allow_blank=True)
    patient_notes = serializers.CharField(required=False, allow_blank=True)


class AppointmentSerializer(serializers.ModelSerializer):
    assignment_id = serializers.IntegerField(read_only=True)
    doctor_name = serializers.SerializerMethodField()
    facility_name = serializers.CharField(source="assignment.facility.name", read_only=True)
    facility_address = serializers.SerializerMethodField()
    scheduled_end_at = serializers.SerializerMethodField()
    specialty_name = serializers.CharField(source="assignment.specialty.name", read_only=True, allow_null=True)

    class Meta:
        model = Appointment
        fields = [
            "id", "assignment_id", "doctor_name", "facility_name",
            "facility_address", "scheduled_end_at", "specialty_name", "appointment_date",
            "start_time", "end_time", "booking_number", "queue_number",
            "consultation_fee", "status", "reason", "patient_notes",
            "created_at", "updated_at",
        ]
        read_only_fields = fields

    def get_doctor_name(self, obj):
        return str(obj.assignment.doctor)

    def get_facility_address(self, obj):
        facility = obj.assignment.facility
        return ", ".join(part for part in [
            facility.address_line_1, facility.district, facility.city,
            facility.province, facility.country,
        ] if part)

    def get_scheduled_end_at(self, obj):
        facility_timezone = ZoneInfo(obj.assignment.facility.timezone)
        local_end = timezone.make_aware(
            datetime.combine(obj.appointment_date, obj.end_time),
            facility_timezone,
        )
        return local_end.isoformat()
