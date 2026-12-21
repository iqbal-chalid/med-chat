# Healthcare demo seed data

Run `python manage.py migrate` and then `python manage.py seed_healthcare` from the Django project directory.

The seed command creates or updates ten fictional demo doctors and assigns bundled, AI-generated sample portraits from `seed_assets/` into Django media storage at `MEDIA_ROOT/doctors/`. These portraits are illustrative development data, not photographs of real clinicians. Re-running the command reuses the same stored filenames.
