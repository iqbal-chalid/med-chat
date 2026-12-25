# Flutter Admin Architecture

The administration client is deliberately separate from `med_chat` (the patient app). It consumes a versioned JSON contract and REST APIs only.

- Django models provide data types, relationships and validation metadata.
- Registered `ModelAdmin` classes provide list/search/form defaults.
- Optional `flutter_admin` dictionaries add frontend-neutral presentation and custom-form metadata.
- `django_flutter_admin` converts those definitions to JSON and exposes permission-checked APIs.
- `med_chat_admin` renders the JSON contract using generic Flutter components.
- Custom forms describe a UI declaratively; a trusted, registered Django handler performs validation and business operations.

See `backends/django_chat/django_flutter_admin/README.md` and `med_chat_admin/README.md` for setup and endpoint details.
