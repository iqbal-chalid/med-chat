from django.db import transaction
from django.shortcuts import get_object_or_404

from rest_framework.exceptions import ValidationError
from rest_framework.generics import (
    ListCreateAPIView,
    RetrieveUpdateDestroyAPIView,
)
from rest_framework.permissions import IsAuthenticated

from .models import Conversation, Message
from .serializers import ConversationSerializer, MessageSerializer
from .responders import SimpleResponder


class ConversationListCreateView(ListCreateAPIView):
    serializer_class = ConversationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Conversation.objects.filter(account=self.request.user)

    def perform_create(self, serializer):
        serializer.save(account=self.request.user)


class ConversationDetailView(RetrieveUpdateDestroyAPIView):
    serializer_class = ConversationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Conversation.objects.filter(account=self.request.user)


class MessageListCreateView(ListCreateAPIView):
    serializer_class = MessageSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Message.objects.filter(
            conversation__account=self.request.user,
            conversation_id=self.kwargs["conversation_id"],
        )

    def perform_create(self, serializer):
        role = serializer.validated_data.get("role")

        # Assistant and system messages are created by the backend, never by the client.
        if role != Message.Role.USER:
            raise ValidationError({"role": "Only USER messages can be submitted."})

        conversation = get_object_or_404(
            Conversation,
            pk=self.kwargs["conversation_id"],
            account=self.request.user,
        )

        # Keep the user message and its automatic response as one atomic exchange.
        with transaction.atomic():
            user_message = serializer.save(conversation=conversation)
            response_content = SimpleResponder().generate_response(user_message.content)

            Message.objects.create(
                conversation=conversation,
                role=Message.Role.ASSISTANT,
                content=response_content,
            )


class MessageDetailView(RetrieveUpdateDestroyAPIView):
    serializer_class = MessageSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Message.objects.filter(conversation__account=self.request.user)

    def perform_update(self, serializer):
        message = serializer.instance

        # Assistant and system messages are backend-owned records.
        if message.role != Message.Role.USER:
            raise ValidationError({"detail": "Only USER messages can be edited."})

        requested_role = serializer.validated_data.get("role", message.role)
        if requested_role != Message.Role.USER:
            raise ValidationError(
                {"role": "Message roles cannot be changed by clients."}
            )

        serializer.save(role=Message.Role.USER)
