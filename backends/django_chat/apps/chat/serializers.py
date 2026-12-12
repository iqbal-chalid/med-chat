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
    client_message_id = serializers.UUIDField(required=False, allow_null=True)


    def validate_client_message_id(self, value):
        if self.instance is not None and value != self.instance.client_message_id:
            raise serializers.ValidationError("client_message_id cannot be changed.")
        return value

    class Meta:
        model = Message
        fields = [
            "id",
            "conversation",
            "role",
            "content",
            "payload",
            "reply_to",
            "client_message_id",
            "processing_status",
            "processing_started_at",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "conversation",
            "reply_to",
            "processing_status",
            "processing_started_at",
            "created_at",
        ]
