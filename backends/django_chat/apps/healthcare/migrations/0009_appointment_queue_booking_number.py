import uuid

from django.db import migrations, models


def populate_booking_identifiers(apps, schema_editor):
    Appointment = apps.get_model("healthcare", "Appointment")
    counters = {}
    for appointment in Appointment.objects.order_by(
        "assignment_id", "appointment_date", "start_time", "end_time", "created_at", "id"
    ).iterator():
        key = (
            appointment.assignment_id,
            appointment.appointment_date,
            appointment.start_time,
            appointment.end_time,
        )
        counters[key] = counters.get(key, 0) + 1
        appointment.queue_number = counters[key]
        appointment.booking_number = (
            f"RSV-{appointment.appointment_date:%Y%m%d}-"
            f"{str(appointment.id).replace('-', '')[:8].upper()}"
        )
        appointment.save(update_fields=["queue_number", "booking_number"])


class Migration(migrations.Migration):
    dependencies = [("healthcare", "0008_doctor_photo")]

    operations = [
        migrations.RemoveConstraint(
            model_name="appointment",
            name="uniq_confirmed_appointment_start",
        ),
        migrations.AddField(
            model_name="appointment",
            name="booking_number",
            field=models.CharField(max_length=40, null=True, editable=False),
        ),
        migrations.AddField(
            model_name="appointment",
            name="queue_number",
            field=models.PositiveIntegerField(null=True),
        ),
        migrations.RunPython(populate_booking_identifiers, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="appointment",
            name="booking_number",
            field=models.CharField(max_length=40, unique=True, editable=False, default=uuid.uuid4),
        ),
        migrations.AlterField(
            model_name="appointment",
            name="queue_number",
            field=models.PositiveIntegerField(default=1),
        ),
        migrations.AddConstraint(
            model_name="appointment",
            constraint=models.UniqueConstraint(
                fields=("assignment", "appointment_date", "start_time", "end_time", "queue_number"),
                name="uniq_appointment_session_queue_number",
            ),
        ),
    ]
