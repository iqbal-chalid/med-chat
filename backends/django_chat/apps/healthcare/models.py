import uuid

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone

from apps.accounts.models import Account


class HealthcareFacility(models.Model):
    """
    A healthcare organization or location.

    Examples:
    - Hospital
    - Clinic
    - Puskesmas
    - Medical center
    """

    class FacilityType(models.TextChoices):
        HOSPITAL = "HOSPITAL", "Hospital"
        CLINIC = "CLINIC", "Clinic"
        PUSKESMAS = "PUSKESMAS", "Puskesmas"
        MEDICAL_CENTER = "MEDICAL_CENTER", "Medical Center"
        OTHER = "OTHER", "Other"

    name = models.CharField(max_length=255)

    facility_type = models.CharField(
        max_length=30,
        choices=FacilityType.choices,
        default=FacilityType.CLINIC,
    )

    parent = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="child_facilities",
    )

    description = models.TextField(blank=True)

    address_line_1 = models.CharField(max_length=255, blank=True)
    address_line_2 = models.CharField(max_length=255, blank=True)
    district = models.CharField(max_length=100, blank=True)
    city = models.CharField(max_length=100, blank=True)
    province = models.CharField(max_length=100, blank=True)
    postal_code = models.CharField(max_length=20, blank=True)
    country = models.CharField(max_length=100, default="Indonesia")

    latitude = models.DecimalField(
        max_digits=8,
        decimal_places=6,
        null=True,
        blank=True,
    )

    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
    )

    phone = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)
    website = models.URLField(blank=True)

    timezone = models.CharField(
        max_length=50,
        default="Asia/Jakarta",
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        indexes = [
            models.Index(fields=["facility_type", "is_active"]),
            models.Index(fields=["city", "province"]),
        ]

    def clean(self):
        super().clean()

        if self.pk and self.parent_id == self.pk:
            raise ValidationError({"parent": "A facility cannot be its own parent."})

    def __str__(self):
        return self.name


class FacilityOperatingHours(models.Model):
    """Regular weekly opening hours for one healthcare facility.

    Each facility has at most one record per weekday. A closed day is
    represented explicitly with ``is_closed=True``; opening and closing
    times are left empty for that record.
    """

    class Weekday(models.IntegerChoices):
        MONDAY = 0, "Monday"
        TUESDAY = 1, "Tuesday"
        WEDNESDAY = 2, "Wednesday"
        THURSDAY = 3, "Thursday"
        FRIDAY = 4, "Friday"
        SATURDAY = 5, "Saturday"
        SUNDAY = 6, "Sunday"

    facility = models.ForeignKey(
        HealthcareFacility,
        on_delete=models.CASCADE,
        related_name="operating_hours",
    )
    weekday = models.PositiveSmallIntegerField(choices=Weekday.choices)
    opens_at = models.TimeField(null=True, blank=True)
    closes_at = models.TimeField(null=True, blank=True)
    is_closed = models.BooleanField(default=False)
    notes = models.CharField(max_length=255, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["weekday"]
        constraints = [
            models.UniqueConstraint(
                fields=["facility", "weekday"],
                name="uniq_facility_operating_weekday",
            ),
            models.CheckConstraint(
                condition=Q(weekday__gte=0, weekday__lte=6),
                name="facility_hours_valid_weekday",
            ),
        ]

    def clean(self):
        super().clean()

        if self.is_closed:
            if self.opens_at or self.closes_at:
                raise ValidationError(
                    "Opening and closing times must be empty when the facility is closed."
                )
            return

        errors = {}
        if not self.opens_at:
            errors["opens_at"] = "Opening time is required for an open day."
        if not self.closes_at:
            errors["closes_at"] = "Closing time is required for an open day."
        if self.opens_at and self.closes_at and self.closes_at <= self.opens_at:
            errors["closes_at"] = "Closing time must be later than opening time."
        if errors:
            raise ValidationError(errors)

    def __str__(self):
        if self.is_closed:
            hours = "Closed"
        elif self.opens_at and self.closes_at:
            hours = f"{self.opens_at:%H:%M}-{self.closes_at:%H:%M}"
        else:
            hours = "Hours not configured"
        return f"{self.facility.name} - {self.get_weekday_display()} ({hours})"


class Department(models.Model):
    """
    A department or service unit within a healthcare facility.
    """

    facility = models.ForeignKey(
        HealthcareFacility,
        on_delete=models.CASCADE,
        related_name="departments",
    )

    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["facility", "name"],
                name="uniq_facility_department_name",
            ),
        ]

    def __str__(self):
        return f"{self.name} - {self.facility.name}"


class MedicalSpecialty(models.Model):
    """
    A standardized medical specialty.

    Examples:
    - General Practice
    - Cardiology
    - Dermatology
    - Pediatrics
    """

    name = models.CharField(
        max_length=150,
        unique=True,
    )

    code = models.SlugField(
        max_length=100,
        unique=True,
        help_text="Stable identifier, e.g. cardiology or general-practice.",
    )

    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "Medical Specialty"
        verbose_name_plural = "Medical Specialties"

    def __str__(self):
        return self.name


class Doctor(models.Model):
    """
    A doctor profile independent of any particular facility.
    """

    full_name = models.CharField(max_length=255)

    professional_title = models.CharField(
        max_length=100,
        blank=True,
        help_text="Example: Dr., Sp.A, Sp.PD",
    )

    bio = models.TextField(blank=True)
    photo = models.ImageField(upload_to="doctors/", blank=True)
    photo_url = models.URLField(blank=True, help_text="Optional legacy/external photo URL.")
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["full_name"]

    def __str__(self):
        if self.professional_title:
            return f"{self.professional_title} {self.full_name}"

        return self.full_name


class DoctorAssignment(models.Model):
    """
    Connects a doctor to a healthcare facility.

    A doctor can work at multiple facilities and can have
    different specialties at different facilities.
    """

    doctor = models.ForeignKey(
        Doctor,
        on_delete=models.CASCADE,
        related_name="assignments",
    )

    facility = models.ForeignKey(
        HealthcareFacility,
        on_delete=models.CASCADE,
        related_name="doctor_assignments",
    )

    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="doctor_assignments",
    )

    specialty = models.ForeignKey(
        MedicalSpecialty,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="doctor_assignments",
    )

    position_title = models.CharField(
        max_length=150,
        blank=True,
    )

    consultation_fee = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )

    effective_from = models.DateField(
        default=timezone.localdate,
    )

    effective_to = models.DateField(
        null=True,
        blank=True,
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["doctor__full_name", "facility__name"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(effective_to__isnull=True)
                    | Q(effective_to__gte=models.F("effective_from"))
                ),
                name="assignment_valid_date_range",
            ),
        ]
        indexes = [
            models.Index(fields=["facility", "is_active"]),
            models.Index(fields=["doctor", "is_active"]),
        ]

    def clean(self):
        super().clean()

        if (
            self.department_id
            and self.facility_id
            and self.department.facility_id != self.facility_id
        ):
            raise ValidationError(
                {"department": ("The department must belong to the selected facility.")}
            )

        if self.effective_to and self.effective_to < self.effective_from:
            raise ValidationError(
                {
                    "effective_to": (
                        "The end date cannot be earlier than the start date."
                    )
                }
            )

    def __str__(self):
        return f"{self.doctor} - {self.facility.name}"


class DoctorSchedule(models.Model):
    """
    Recurring weekly working schedule for a doctor assignment.

    Times are local wall-clock times in the facility's timezone.
    """

    class Weekday(models.IntegerChoices):
        MONDAY = 0, "Monday"
        TUESDAY = 1, "Tuesday"
        WEDNESDAY = 2, "Wednesday"
        THURSDAY = 3, "Thursday"
        FRIDAY = 4, "Friday"
        SATURDAY = 5, "Saturday"
        SUNDAY = 6, "Sunday"

    assignment = models.ForeignKey(
        DoctorAssignment,
        on_delete=models.CASCADE,
        related_name="schedules",
    )

    weekday = models.PositiveSmallIntegerField(
        choices=Weekday.choices,
    )

    session_name = models.CharField(
        max_length=100,
        blank=True,
        help_text="Example: Morning, Afternoon, Evening",
    )

    start_time = models.TimeField()
    end_time = models.TimeField()

    effective_from = models.DateField(
        default=timezone.localdate,
    )

    effective_to = models.DateField(
        null=True,
        blank=True,
    )

    notes = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["weekday", "start_time"]
        constraints = [
            models.CheckConstraint(
                condition=Q(weekday__gte=0, weekday__lte=6),
                name="schedule_valid_weekday",
            ),
            models.CheckConstraint(
                condition=Q(end_time__gt=models.F("start_time")),
                name="schedule_valid_time_range",
            ),
            models.CheckConstraint(
                condition=(
                    Q(effective_to__isnull=True)
                    | Q(effective_to__gte=models.F("effective_from"))
                ),
                name="schedule_valid_date_range",
            ),
        ]
        indexes = [
            models.Index(
                fields=["assignment", "weekday", "is_active"],
            ),
        ]

    def clean(self):
        super().clean()

        if self.start_time and self.end_time:
            if self.end_time <= self.start_time:
                raise ValidationError(
                    {"end_time": "End time must be later than start time."}
                )

        if self.effective_to and self.effective_to < self.effective_from:
            raise ValidationError(
                {
                    "effective_to": (
                        "The end date cannot be earlier than the start date."
                    )
                }
            )

    def __str__(self):
        return (
            f"{self.assignment.doctor} - "
            f"{self.get_weekday_display()} "
            f"{self.start_time:%H:%M}-{self.end_time:%H:%M}"
        )


class Appointment(models.Model):
    """
    A patient's confirmed appointment with a doctor.

    The appointment belongs to a specific doctor assignment,
    which identifies both the doctor and healthcare facility.
    """

    class Status(models.TextChoices):
        CONFIRMED = "CONFIRMED", "Confirmed"
        CANCELLED = "CANCELLED", "Cancelled"
        COMPLETED = "COMPLETED", "Completed"
        NO_SHOW = "NO_SHOW", "No Show"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    # Stable client-generated key makes booking retries idempotent.
    booking_key = models.UUIDField(null=True, blank=True, editable=False)

    booking_number = models.CharField(max_length=40, unique=True, editable=False, default=uuid.uuid4)
    queue_number = models.PositiveIntegerField(default=1)

    account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        related_name="appointments",
    )

    assignment = models.ForeignKey(
        DoctorAssignment,
        on_delete=models.PROTECT,
        related_name="appointments",
    )

    appointment_date = models.DateField()

    start_time = models.TimeField()
    end_time = models.TimeField()

    consultation_fee = models.DecimalField(
        max_digits=12,
        decimal_places=2,
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.CONFIRMED,
    )

    reason = models.CharField(
        max_length=255,
        blank=True,
    )

    patient_notes = models.TextField(blank=True)

    cancellation_reason = models.CharField(
        max_length=255,
        blank=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = [
            "-appointment_date",
            "start_time",
        ]

        constraints = [
            models.CheckConstraint(
                condition=Q(end_time__gt=models.F("start_time")),
                name="appointment_valid_time_range",
            ),
            models.CheckConstraint(
                condition=Q(consultation_fee__gte=0),
                name="appointment_nonnegative_fee",
            ),
            models.UniqueConstraint(
                fields=[
                    "assignment",
                    "appointment_date",
                    "start_time",
                    "end_time",
                    "queue_number",
                ],
                name="uniq_appointment_session_queue_number",
            ),
            models.UniqueConstraint(
                fields=["account", "booking_key"],
                condition=Q(booking_key__isnull=False),
                name="uniq_account_appointment_booking_key",
            ),
        ]

        indexes = [
            models.Index(
                fields=["account", "appointment_date"],
            ),
            models.Index(
                fields=["assignment", "appointment_date", "status"],
            ),
        ]

    def clean(self):
        super().clean()

        if self.start_time and self.end_time:
            if self.end_time <= self.start_time:
                raise ValidationError(
                    {"end_time": "End time must be later than start time."}
                )

        if self.consultation_fee is not None:
            if self.consultation_fee < 0:
                raise ValidationError({"consultation_fee": "Fee cannot be negative."})

    def __str__(self):
        return (
            f"{self.account} - "
            f"{self.assignment.doctor.full_name} - "
            f"{self.appointment_date} "
            f"{self.start_time:%H:%M}"
        )
