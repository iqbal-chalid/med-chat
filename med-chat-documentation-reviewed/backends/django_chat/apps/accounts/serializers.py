from django.contrib.auth import authenticate, get_user_model
from rest_framework import serializers


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )

    def validate(self, attrs):
        User = get_user_model()

        email = attrs["email"]
        password = attrs["password"]

        # Email is not unique by default in Django's User model.
        # Require exactly one matching user.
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
