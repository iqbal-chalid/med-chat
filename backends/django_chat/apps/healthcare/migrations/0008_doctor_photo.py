from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("healthcare", "0007_appointment_booking_key")]

    operations = [
        migrations.AddField(
            model_name="doctor",
            name="photo",
            field=models.ImageField(blank=True, upload_to="doctors/"),
        ),
    ]
