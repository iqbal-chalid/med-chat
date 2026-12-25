from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework.exceptions import ValidationError


class WebAdminModelSerializer(serializers.ModelSerializer):
    def create(self, validated_data):
        many_to_many = {}
        for field in self.Meta.model._meta.many_to_many:
            if field.name in validated_data:
                many_to_many[field.name] = validated_data.pop(field.name)
        instance = self.Meta.model(**validated_data)
        self._full_clean(instance)
        instance.save()
        for name, values in many_to_many.items():
            getattr(instance, name).set(values)
        return instance

    def update(self, instance, validated_data):
        many_to_many = {}
        for field in self.Meta.model._meta.many_to_many:
            if field.name in validated_data:
                many_to_many[field.name] = validated_data.pop(field.name)
        for name, value in validated_data.items():
            setattr(instance, name, value)
        self._full_clean(instance)
        instance.save()
        for name, values in many_to_many.items():
            getattr(instance, name).set(values)
        return instance

    @staticmethod
    def _full_clean(instance):
        try:
            instance.full_clean()
        except DjangoValidationError as exc:
            raise ValidationError(getattr(exc, "message_dict", exc.messages)) from exc


class build_model_serializer:
    @staticmethod
    def create(model, model_admin=None, request=None):
        # Respect the registered Django ModelAdmin field configuration. Never
        # expose every model field blindly through the generic Admin API.
        if model_admin is not None:
            configured_fields = model_admin.get_fields(request)
            readonly = set(model_admin.get_readonly_fields(request))
        else:
            configured_fields = [field.name for field in model._meta.concrete_fields]
            readonly = set()

        field_names = []
        for name in configured_fields:
            try:
                field = model._meta.get_field(name)
            except Exception:
                # Ignore ModelAdmin display callables and non-model fields.
                continue
            if field.name not in field_names:
                field_names.append(field.name)

        # Include the primary key in responses, but never allow it to be written.
        pk_name = model._meta.pk.name
        if pk_name not in field_names:
            field_names.insert(0, pk_name)
        readonly.add(pk_name)

        meta = type("Meta", (), {
            "model": model,
            "fields": tuple(field_names),
            "read_only_fields": tuple(readonly),
        })
        return type(f"{model.__name__}WebAdminSerializer", (WebAdminModelSerializer,), {"Meta": meta})
