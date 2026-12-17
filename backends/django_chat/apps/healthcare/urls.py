from django.urls import path

from .views import (
    AppointmentAvailabilityView,
    AppointmentBookingUiView,
    AppointmentCancelView,
    AppointmentListCreateView,
    DoctorAssignmentListView,
    SpecialtyListView,
)

urlpatterns = [
    path("booking-ui/", AppointmentBookingUiView.as_view(), name="healthcare-booking-ui"),
    path("specialties/", SpecialtyListView.as_view(), name="healthcare-specialties"),
    path("doctors/", DoctorAssignmentListView.as_view(), name="healthcare-doctors"),
    path("availability/", AppointmentAvailabilityView.as_view(), name="healthcare-availability"),
    path("appointments/", AppointmentListCreateView.as_view(), name="healthcare-appointments"),
    path("appointments/<uuid:appointment_id>/cancel/", AppointmentCancelView.as_view(), name="healthcare-appointment-cancel"),
]
