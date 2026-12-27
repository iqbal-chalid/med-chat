from django.contrib import admin
from django.contrib.auth.models import AnonymousUser
from types import SimpleNamespace
from django.db import models


FIELD_WIDGETS = {
    models.BooleanField: "switch",
    models.DateField: "date",
    models.DateTimeField: "datetime",
    models.TimeField: "time",
    models.IntegerField: "number",
    models.FloatField: "number",
    models.DecimalField: "number",
    models.EmailField: "email",
    models.URLField: "url",
    models.TextField: "multiline",
    models.ImageField: "image",
    models.FileField: "file",
    models.ForeignKey: "relationship",
    models.OneToOneField: "relationship",
    models.ManyToManyField: "multiselect",
}


def _widget_for(field):
    for field_type, widget in FIELD_WIDGETS.items():
        if isinstance(field, field_type):
            return widget
    return "text"


def _field_metadata(field, overrides=None):
    overrides = overrides or {}
    data = {
        "name": field.name,
        "label": str(field.verbose_name).capitalize(),
        "type": field.get_internal_type(),
        "widget": overrides.get("widget", _widget_for(field)),
        "required": not field.blank and not field.null and not field.has_default(),
        "nullable": bool(field.null),
        "read_only": bool(getattr(field, "auto_created", False) or field.primary_key),
        "primary_key": bool(field.primary_key),
        "help_text": str(field.help_text or ""),
    }
    if getattr(field, "choices", None):
        data["choices"] = [{"value": value, "label": str(label)} for value, label in field.choices]
    if getattr(field, "max_length", None):
        data["max_length"] = field.max_length
    if isinstance(field, (models.ForeignKey, models.OneToOneField, models.ManyToManyField)):
        data["related_model"] = f"{field.remote_field.model._meta.app_label}.{field.remote_field.model._meta.model_name}"
    data.update({k: v for k, v in overrides.items() if k not in {"widget"}})
    return data


def _model_admin(model):
    return admin.site._registry.get(model)


def model_metadata(model, model_admin):
    config = getattr(model_admin, "web_admin", {}) or {}
    field_overrides = config.get("fields", {})
    # Some built-in ModelAdmin subclasses inspect request.user while building
    # their fieldsets. An anonymous metadata request yields the safe default
    # shape without granting or assuming any user's permissions.
    metadata_request = SimpleNamespace(user=AnonymousUser())
    list_names = model_admin.get_list_display(metadata_request) if model_admin else ("__str__",)
    columns = []
    for name in list_names:
        if name == "__str__":
            continue
        try:
            field = model._meta.get_field(name)
        except Exception:
            # Python display methods are not automatically executable/renderable in the web client.
            continue
        override = field_overrides.get(name, {})
        columns.append({"name": name, "label": override.get("label", str(field.verbose_name).capitalize()), "widget": override.get("list_widget", override.get("widget", _widget_for(field)))})
    if not columns:
        columns.append({"name": "__str__", "label": "Object", "widget": "text"})

    form_names = model_admin.get_fields(metadata_request) if model_admin else [f.name for f in model._meta.fields]
    form_fields = []
    for name in form_names:
        if name in ("__str__",):
            continue
        try:
            field = model._meta.get_field(name)
        except Exception:
            continue
        if name in (model_admin.readonly_fields if model_admin else ()):
            override = {**field_overrides.get(name, {}), "read_only": True}
        else:
            override = field_overrides.get(name, {})
        form_fields.append(_field_metadata(field, override))

    return {
        "model": f"{model._meta.app_label}.{model._meta.model_name}",
        "label": config.get("label", str(model._meta.verbose_name_plural).capitalize()),
        "icon": config.get("icon", "database"),
        "display": config.get("display", "table"),
        "permissions": {"view": True, "add": True, "change": True, "delete": True},
        "list": {"columns": columns, "search": bool(model_admin and model_admin.search_fields), "filters": [str(item) for item in model_admin.list_filter] if model_admin else [], "page_size": getattr(model_admin, "list_per_page", 25)},
        "form": {"fields": form_fields},
        "custom_forms": config.get("forms", {}),
    }


def registered_models():
    for model, model_admin in admin.site._registry.items():
        opts = model._meta
        if opts.proxy or opts.auto_created:
            continue
        yield model, model_admin


def all_metadata():
    apps = {}
    for model, model_admin in registered_models():
        item = model_metadata(model, model_admin)
        apps.setdefault(model._meta.app_label, {"label": model._meta.app_config.verbose_name, "models": []})["models"].append(item)
    return {"schema_version": "1.0", "application": "MedChat Web Admin", "apps": apps}


def resolve_model(app_label, model_name):
    for model, model_admin in registered_models():
        if model._meta.app_label == app_label and model._meta.model_name == model_name:
            return model, model_admin
    return None, None
