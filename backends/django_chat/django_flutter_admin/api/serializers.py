from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework.exceptions import ValidationError


class FlutterAdminModelSerializer(serializers.ModelSerializer):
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
    def create(model):
        meta = type("Meta", (), {"model": model, "fields": "__all__"})
        return type(f"{model.__name__}FlutterAdminSerializer", (FlutterAdminModelSerializer,), {"Meta": meta})
