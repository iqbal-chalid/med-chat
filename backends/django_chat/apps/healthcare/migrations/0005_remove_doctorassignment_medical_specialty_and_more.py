from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        (
            "healthcare",
            "0004_populate_medical_specialties",
        ),
    ]

    operations = [
        migrations.RemoveField(
            model_name="doctorassignment",
            name="specialty",
        ),
        migrations.RenameField(
            model_name="doctorassignment",
            old_name="medical_specialty",
            new_name="specialty",
        ),
    ]
