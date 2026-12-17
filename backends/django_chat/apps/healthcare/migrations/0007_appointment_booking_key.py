from django.db import migrations, models
from django.db.models import Q


class Migration(migrations.Migration):
    dependencies = [
        ("healthcare", "0006_facilityoperatinghours"),
    ]

    operations = [
        migrations.AddField(
            model_name="appointment",
            name="booking_key",
            field=models.UUIDField(blank=True, editable=False, null=True),
        ),
        migrations.AddConstraint(
            model_name="appointment",
            constraint=models.UniqueConstraint(
                fields=("account", "booking_key"),
                condition=Q(booking_key__isnull=False),
                name="uniq_account_appointment_booking_key",
            ),
        ),
    ]
