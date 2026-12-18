from django.contrib.auth import authenticate, get_user_model
from rest_framework import serializers

from .models import Account


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        User = get_user_model()
        email = attrs["email"]
        password = attrs["password"]
        users = User.objects.filter(email__iexact=email)

        if users.count() != 1:
            raise serializers.ValidationError("Invalid email or password.")

        user = users.first()
        authenticated_user = authenticate(
            request=self.context.get("request"),
            username=user.get_username(),
            password=password,
        )

        if authenticated_user is None:
            raise serializers.ValidationError("Invalid email or password.")
        if not authenticated_user.is_active:
            raise serializers.ValidationError("This account is inactive.")

        attrs["user"] = authenticated_user
        return attrs


class AccountProfileSerializer(serializers.ModelSerializer):
    email = serializers.SerializerMethodField()
    username = serializers.SerializerMethodField()

    class Meta:
        model = Account
        fields = ("id", "full_name", "email", "username", "created_at")
        read_only_fields = ("id", "email", "username", "created_at")

    def get_linked_django_user(self, obj):
        identity = obj.auth_identities.filter(provider="django").first()
        if identity is None:
            return None
        User = get_user_model()
        try:
            return User.objects.filter(pk=identity.provider_user_id).first()
        except (ValueError, TypeError):
            return None

    def get_email(self, obj):
        user = self.get_linked_django_user(obj)
        return user.email if user else ""

    def get_username(self, obj):
        user = self.get_linked_django_user(obj)
        return user.get_username() if user else ""

    def validate_full_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Name cannot be empty.")
        if len(value) > 150:
            raise serializers.ValidationError("Name cannot exceed 150 characters.")
        return value
