# MedChat Web Admin Architecture

- `med_chat_admin/` is the React/Next.js web administration frontend. It is configured for static export and calls Django over REST/JSON.
- `backends/django_chat/web_admin_api/` is the centralized, frontend-independent Admin API bridge. It exposes metadata, authentication, permission-checked model CRUD, and custom-form submission.
- Individual Django apps continue to own their models, business rules, validation, and domain APIs. The centralized Admin API coordinates access; it does not take ownership of business logic.
- Django's registered `ModelAdmin` configuration is the source of model list/form defaults. Optional `web_admin` dictionaries provide frontend metadata and custom forms.
- Admin authentication uses Django staff credentials and maps the authenticated MedChat account to an active Django staff user. Django remains authoritative for permissions.
- The Flutter patient application in `med_chat/` is separate and is not changed by the Admin frontend replacement.

## API endpoints

See `backends/django_chat/web_admin_api/README.md` for the endpoint contract and configuration details.

## Static hosting

Build the frontend with `npm run build`. Next.js static export writes the deployable files to `out/`. Configure `NEXT_PUBLIC_API_BASE_URL` at build time to point to the Django Admin API base URL (for example, `/api/admin/` when served from the same origin, or the full API URL when served separately).
