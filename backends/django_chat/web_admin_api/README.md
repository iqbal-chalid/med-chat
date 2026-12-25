# MedChat Web Admin API

A frontend-independent, JSON-driven administration API for MedChat's web Admin. It derives model and list/form metadata from Django models and registered `ModelAdmin` classes, while keeping data access, validation, permissions, and custom submissions on the Django server.

## Django integration

1. Add `web_admin_api` to `INSTALLED_APPS`.
2. Include `path("api/admin/", include("web_admin_api.api.urls"))` in the root URL configuration.
3. Ensure Django REST Framework uses the project's account JWT authentication.
4. Link an authenticated application `Account` to a Django `auth.User` using an `AuthIdentity` with `provider="django"` and `provider_user_id=str(user.pk)`. The linked Django user must be active, staff, and have the relevant model permissions.

The API denies access unless that staff link exists. It does not treat a normal patient account as an administrator.

## Endpoints

- `POST /api/admin/auth/login/` – authenticate with a Django staff username/password and receive access/refresh tokens plus the user profile.
- `GET /api/admin/auth/me/` – return the linked staff profile for the current access token.
- `GET /api/admin/metadata/` – model, list, form, custom form and permission metadata.
- `GET /api/admin/models/{app_label}/{model_name}/` – paginated records; accepts `search`, `page`, and `page_size`.
- `POST /api/admin/models/{app_label}/{model_name}/` – create.
- `GET /api/admin/models/{app_label}/{model_name}/{pk}/` – retrieve.
- `PATCH` / `PUT` on the detail endpoint – update.
- `DELETE` on the detail endpoint – delete.
- `POST /api/admin/forms/{form_name}/submit/` – submit a registered custom form.

All endpoints except login require a Bearer access token and a linked active Django staff user. Model operations check Django `view`, `add`, `change`, and `delete` permissions. Querysets use the registered `ModelAdmin.get_queryset()` implementation. Server-side model `full_clean()` runs before generic create/update saves.

## ModelAdmin metadata

Add optional metadata to a registered `ModelAdmin` using `web_admin`:

```python
web_admin = {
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

Without `web_admin`, the bridge derives a default interface from the model and existing Django Admin configuration.

## Custom forms

Custom forms are declarative JSON-compatible dictionaries under `web_admin["forms"]`. They are independent of model CRUD and can collect fields from multiple models or represent a workflow. Register trusted server-side handlers; clients cannot supply executable code:

```python
from web_admin_api.registry import register_form_handler

@register_form_handler("create_healthcare_facility")
def create_facility(*, request, data):
    # Validate inputs, apply business rules, save, and return JSON-compatible data.
    ...
```

Custom handlers must enforce any additional object/facility scoping required by the business workflow. The configured permission is checked before the handler runs.

## Frontend contract

The API is intentionally independent of React, Flutter, or any other frontend. The current client is `med_chat_admin/`, a Next.js application configured for static export. Keep frontend code dependent on the versioned JSON contract (`schema_version`), not on Django class names or Python implementation details.
