# Django Flutter Admin Bridge

A reusable, JSON-driven administration API for Flutter clients. It derives model and list/form metadata from Django models and registered `ModelAdmin` classes, while keeping all data access, validation, permissions, and custom submissions on the server.

## Install in a Django project

1. Add `django_flutter_admin` to `INSTALLED_APPS`.
2. Include `path("api/admin/", include("django_flutter_admin.api.urls"))` in the root URL configuration.
3. Ensure Django REST Framework uses the project's account JWT authentication.
4. Link an authenticated application `Account` to a Django `auth.User` using an `AuthIdentity` with `provider="django"` and `provider_user_id=str(user.pk)`. The linked Django user must be active, staff, and have the relevant model permissions.

The bridge deliberately denies access unless that staff link exists. It does not treat a normal patient account as an administrator.

## Endpoints

- `GET /api/admin/metadata/` – model, list, form, custom form and permission metadata.
- `GET /api/admin/models/{app_label}/{model_name}/` – paginated records; accepts `search`, `page`, and `page_size`.
- `POST /api/admin/models/{app_label}/{model_name}/` – create.
- `GET /api/admin/models/{app_label}/{model_name}/{pk}/` – retrieve.
- `PATCH` / `PUT` on the detail endpoint – update.
- `DELETE` on the detail endpoint – delete.
- `POST /api/admin/forms/{form_name}/submit/` – submit a registered custom form.

All endpoints require a Bearer access token and a linked active Django staff user. Model operations additionally check Django's `view`, `add`, `change`, and `delete` permissions. Querysets are based on the registered `ModelAdmin.get_queryset()` implementation. Server-side model `full_clean()` runs before generic create/update saves.

## ModelAdmin extensions

Add optional metadata to any registered `ModelAdmin`:

```python
flutter_admin = {
    "label": "Doctors",
    "icon": "stethoscope",
    "display": "table",
    "fields": {
        "full_name": {"label": "Doctor name"},
        "photo": {"widget": "image", "list_widget": "avatar"},
    },
    "forms": {},
}
```

Without `flutter_admin`, the bridge derives a default interface from the model and existing admin configuration. Python display methods/callables are intentionally not executed in Flutter metadata.

## Custom forms

Custom forms are declarative JSON-compatible dictionaries under `flutter_admin["forms"]`. They are independent of model CRUD and can collect fields from multiple models or represent a workflow.

```python
flutter_admin = {
    "forms": {
        "facility_quick_create": {
            "title": "Register facility",
            "permission": "healthcare.add_healthcarefacility",
            "fields": [
                {"name": "name", "label": "Facility name", "widget": "text", "required": True},
                {"name": "facility_type", "widget": "select", "choices": [
                    {"value": "CLINIC", "label": "Clinic"}
                ]},
            ],
            "submit_action": "create_healthcare_facility",
        }
    }
}
```

Register the trusted server-side handler; clients cannot supply executable code:

```python
from django_flutter_admin.registry import register_form_handler

@register_form_handler("create_healthcare_facility")
def create_facility(*, request, data):
    # Validate inputs, apply business rules, save, and return JSON-compatible data.
    ...
```

The healthcare app includes a working example of this pattern. Custom handlers must enforce any additional object/facility scoping required by the business workflow. The configured permission is checked before the handler runs.

## Current first-release scope

The initial Flutter client includes dynamic app/model navigation, searchable record lists, generated create/edit forms, delete confirmation, and declarative custom forms. Basic text, multiline, numeric, email, boolean, date/time, choice, relationship placeholder, image/file placeholder widgets are recognized in metadata. Relationship pickers, upload transport, advanced filters, multi-step/conditional forms, inline editing, and custom Flutter screen plugins are extension points, not complete features yet.

The JSON contract is versioned (`schema_version`). Keep Flutter dependent on this contract, not on Django class names or Python implementation details.
