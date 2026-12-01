from django.db import migrations
from django.utils.text import slugify


def populate_medical_specialties(apps, schema_editor):
    DoctorAssignment = apps.get_model(
        "healthcare",
        "DoctorAssignment",
    )
    MedicalSpecialty = apps.get_model(
        "healthcare",
        "MedicalSpecialty",
    )

    db_alias = schema_editor.connection.alias

    assignments = (
        DoctorAssignment.objects.using(db_alias)
        .exclude(specialty__isnull=True)
        .exclude(specialty="")
        .order_by("id")
    )

    for assignment in assignments.iterator():
        specialty_name = assignment.specialty.strip()

        if not specialty_name:
            continue

        specialty = (
            MedicalSpecialty.objects.using(db_alias).filter(name=specialty_name).first()
        )

        if specialty is None:
            base_code = slugify(specialty_name)[:100] or "specialty"
            code = base_code
            suffix = 2

            while MedicalSpecialty.objects.using(db_alias).filter(code=code).exists():
                suffix_text = f"-{suffix}"
                code = f"{base_code[:100 - len(suffix_text)]}{suffix_text}"
                suffix += 1

            specialty = MedicalSpecialty.objects.using(db_alias).create(
                name=specialty_name,
                code=code,
            )

        assignment.medical_specialty_id = specialty.pk
        assignment.save(
            using=db_alias,
            update_fields=["medical_specialty"],
        )


class Migration(migrations.Migration):

    dependencies = [
        (
            "healthcare",
            "0003_medicalspecialty_doctorassignment_medical_specialty",
        ),
    ]

    operations = [
        migrations.RunPython(
            populate_medical_specialties,
            migrations.RunPython.noop,
        ),
    ]
