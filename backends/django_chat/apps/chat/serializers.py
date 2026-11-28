from rest_framework import serializers

from .models import Conversation, Message


class ConversationSerializer(serializers.ModelSerializer):

    class Meta:
        model = Conversation
        fields = [
            "id",
            "account",
            "session_number",
            "title",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "account",
            "session_number",
            "created_at",
            "updated_at",
        ]


class MessageSerializer(serializers.ModelSerializer):

    class Meta:
        model = Message
        fields = [
            "id",
            "conversation",
            "role",
            "content",
            "payload",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "conversation",
            "created_at",
        ]
