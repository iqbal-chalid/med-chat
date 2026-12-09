from rest_framework import serializers

from .models import AppSetting, LocalizedContent


class AppSettingSerializer(serializers.ModelSerializer):
    class Meta:
        model = AppSetting
        fields = [
            "key",
            "value",
            "category",
            "description",
        ]


class LocalizedContentSerializer(serializers.ModelSerializer):
    class Meta:
        model = LocalizedContent
        fields = [
            "key",
            "language_code",
            "content",
            "description",
        ]
