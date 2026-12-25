from django.contrib import admin

from django.core.exceptions import ValidationError

from web_admin_api.registry import register_form_handler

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


class FacilityOperatingHoursInline(admin.TabularInline):
    model = FacilityOperatingHours
    extra = 0
    fields = ("weekday", "opens_at", "closes_at", "is_closed", "notes")
    ordering = ("weekday",)


@admin.register(HealthcareFacility)
class HealthcareFacilityAdmin(admin.ModelAdmin):
    web_admin = {
        "icon": "hospital",
        "forms": {
            "facility_quick_create": {
                "title": "Register Healthcare Facility",
                "submit_label": "Create facility",
                "permission": "healthcare.add_healthcarefacility",
                "fields": [
                    {"name": "name", "label": "Facility name", "widget": "text", "required": True},
                    {"name": "facility_type", "label": "Facility type", "widget": "select", "required": True,
                     "choices": [{"value": value, "label": label} for value, label in HealthcareFacility.FacilityType.choices]},
                    {"name": "city", "label": "City", "widget": "text"},
                    {"name": "province", "label": "Province", "widget": "text"},
                    {"name": "phone", "label": "Phone", "widget": "text"},
                ],
                "submit_action": "create_healthcare_facility",
            }
        },
    }
    list_display = (
        "name",
        "facility_type",
        "city",
        "province",
        "parent",
        "is_active",
    )

    list_filter = (
        "facility_type",
        "province",
        "city",
        "is_active",
    )

    search_fields = (
        "name",
        "address_line_1",
        "city",
        "province",
        "phone",
        "email",
    )

    autocomplete_fields = ("parent",)
    inlines = (FacilityOperatingHoursInline,)

    readonly_fields = (
        "created_at",
        "updated_at",
    )


@admin.register(FacilityOperatingHours)
class FacilityOperatingHoursAdmin(admin.ModelAdmin):
    list_display = (
        "facility",
        "weekday",
        "opens_at",
        "closes_at",
        "is_closed",
    )
    list_filter = ("weekday", "is_closed", "facility")
    search_fields = ("facility__name", "notes")
    autocomplete_fields = ("facility",)


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "facility",
        "is_active",
    )

    list_filter = (
        "facility__facility_type",
        "is_active",
    )

    search_fields = (
        "name",
        "facility__name",
    )

    autocomplete_fields = ("facility",)

    readonly_fields = (
        "created_at",
        "updated_at",
    )


@admin.register(MedicalSpecialty)
class MedicalSpecialtyAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "code",
        "is_active",
    )

    list_filter = ("is_active",)

    search_fields = (
        "name",
        "code",
        "description",
    )

    prepopulated_fields = {
        "code": ("name",),
    }

    readonly_fields = (
        "created_at",
        "updated_at",
    )


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = (
        "full_name",
        "professional_title",
        "photo",
        "is_active",
    )

    list_filter = ("is_active",)

    search_fields = (
        "full_name",
        "professional_title",
        "photo_url",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )


@admin.register(DoctorAssignment)
class DoctorAssignmentAdmin(admin.ModelAdmin):
    list_display = (
        "doctor",
        "facility",
        "department",
        "specialty",
        "consultation_fee",
        "effective_from",
        "effective_to",
        "is_active",
    )

    list_filter = (
        "facility__facility_type",
        "facility",
        "specialty",
        "is_active",
    )

    search_fields = (
        "doctor__full_name",
        "facility__name",
        "department__name",
        "specialty__name",
        "specialty__code",
        "position_title",
    )

    autocomplete_fields = (
        "doctor",
        "facility",
        "department",
        "specialty",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )


@admin.register(DoctorSchedule)
class DoctorScheduleAdmin(admin.ModelAdmin):
    list_display = (
        "assignment",
        "weekday",
        "session_name",
        "start_time",
        "end_time",
        "effective_from",
        "effective_to",
        "is_active",
    )

    list_filter = (
        "weekday",
        "assignment__facility",
        "is_active",
    )

    search_fields = (
        "assignment__doctor__full_name",
        "assignment__facility__name",
        "assignment__specialty__name",
        "session_name",
    )

    autocomplete_fields = ("assignment",)

    readonly_fields = (
        "created_at",
        "updated_at",
    )


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "account",
        "get_doctor",
        "get_facility",
        "appointment_date",
        "start_time",
        "end_time",
        "consultation_fee",
        "status",
    )

    list_filter = (
        "status",
        "appointment_date",
        "assignment__facility",
    )

    search_fields = (
        "id",
        "account__id",
        "assignment__doctor__full_name",
        "assignment__facility__name",
    )

    readonly_fields = (
        "id",
        "created_at",
        "updated_at",
    )

    raw_id_fields = (
        "account",
        "assignment",
    )

    date_hierarchy = "appointment_date"

    @admin.display(description="Doctor")
    def get_doctor(self, obj):
        return obj.assignment.doctor

    @admin.display(description="Facility")
    def get_facility(self, obj):
        return obj.assignment.facility


@register_form_handler("create_healthcare_facility")
def create_healthcare_facility(*, request, data):
    """Example custom-form handler; validation and persistence stay in Django."""
    allowed = {"name", "facility_type", "city", "province", "phone"}
    facility = HealthcareFacility(**{key: value for key, value in data.items() if key in allowed})
    try:
        facility.full_clean()
        facility.save()
    except ValidationError as exc:
        from rest_framework.exceptions import ValidationError as APIValidationError
        raise APIValidationError(getattr(exc, "message_dict", exc.messages)) from exc
    return {"success": True, "id": str(facility.pk), "name": facility.name}
