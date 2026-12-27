# MedChat Admin (React)

Next.js + TypeScript web administration frontend for MedChat. The patient application remains Flutter in `../med_chat/`.

## Requirements

- Node.js 20.9 or newer
- npm
- A running MedChat Django backend with `web_admin_api` enabled

## Configure the API

Create `.env.local` for local development:

```env
NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000/api/admin/
```

Use the appropriate API origin for a physical Android device, hosted environment, or PythonAnywhere deployment. The value is embedded at build time; rebuild after changing it.

If the frontend and backend are served from the same origin, use:

```env
NEXT_PUBLIC_API_BASE_URL=/api/admin/
```

## Run locally

```bash
npm install
npm run dev
```

Open `http://localhost:3000`. Sign in using an active Django staff username and password linked to a MedChat `Account` through `AuthIdentity` (`provider="django"`).

## Static production build

```bash
npm run build
```

The `next.config.ts` static export configuration writes the deployable site to `out/`. Upload the contents of `out/` to the static web hosting directory. No Node.js server is required at runtime. The browser calls the Django REST API directly, so configure Django CORS and HTTPS appropriately when the frontend and API have different origins.

## Current implementation scope

- Django staff username/password login.
- Session restoration through `/auth/me/`.
- Dynamic navigation based on Django Admin metadata and view permissions.
- Dashboard overview of Django apps and registered models.
- Searchable, paginated model record tables.
- Responsive desktop and mobile navigation.

Record create/edit/delete forms, advanced filters, relationship pickers, uploads, and custom workflow forms are the next implementation phase. The corresponding API endpoints and metadata are preserved for those features.


## Generic Django Admin CRUD

The Web Admin now provides generic model record workflows driven by the Django Admin metadata API:

- List records with configured columns, search and pagination.
- Open a record detail view.
- Create records when the staff user has Django add permission.
- Edit records when the staff user has Django change permission.
- Delete records when the staff user has Django delete permission.
- Render common Django field widgets, static choices, foreign-key selectors and many-to-many selectors.
- Validate create/update requests through each model's Django `ModelAdmin` form.
- Invoke `ModelAdmin.save_model()`, `save_related()`, `delete_model()`, and Django admin log hooks so project-specific admin behavior is retained.
- Resolve relationship choices through the authenticated `models/<app>/<model>/choices/` endpoint.

Django remains the source of truth for model registration, configured fields, and authorization. The frontend hides actions the user cannot perform; the API independently checks permissions for every operation.
