from django.shortcuts import get_object_or_404

from rest_framework.exceptions import APIException, ValidationError
from rest_framework.generics import (
    ListCreateAPIView,
    RetrieveUpdateDestroyAPIView,
)
from rest_framework.permissions import IsAuthenticated

from .models import Conversation, Message
from .serializers import ConversationSerializer, MessageSerializer
from .responders import AIProviderError, get_responder

import logging
import time

logger = logging.getLogger(__name__)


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

    HISTORY_LIMIT = 20

    def create(self, request, *args, **kwargs):
        request_start = time.perf_counter()

        logger.info(
            "[CHAT] Request received | conversation=%s",
            self.kwargs["conversation_id"],
        )

        try:
            response = super().create(request, *args, **kwargs)

            return response

        finally:
            total_duration = time.perf_counter() - request_start

            logger.info(
                "[CHAT] Request finished | duration=%.2fs",
                total_duration,
            )

    def get_queryset(self):
        return Message.objects.filter(
            conversation__account=self.request.user,
            conversation_id=self.kwargs["conversation_id"],
        )

    def perform_create(self, serializer):
        total_start = time.perf_counter()

        role = serializer.validated_data.get("role")

        if role != Message.Role.USER:
            raise ValidationError({"role": "Only USER messages can be submitted."})

        conversation = get_object_or_404(
            Conversation,
            pk=self.kwargs["conversation_id"],
            account=self.request.user,
        )

        # 1. Save user message
        stage_start = time.perf_counter()

        user_message = serializer.save(conversation=conversation)

        logger.info(
            "[CHAT] User message saved | duration=%.3fs",
            time.perf_counter() - stage_start,
        )

        # 2. Retrieve conversation history
        stage_start = time.perf_counter()

        history = list(
            Message.objects.filter(
                conversation=conversation,
                role__in=[
                    Message.Role.USER,
                    Message.Role.ASSISTANT,
                ],
            ).order_by("-created_at", "-id")[: self.HISTORY_LIMIT]
        )

        history.reverse()

        messages = [
            {
                "role": message.role.lower(),
                "content": message.content,
            }
            for message in history
        ]

        logger.info(
            "[CHAT] History prepared | messages=%d | duration=%.3fs",
            len(messages),
            time.perf_counter() - stage_start,
        )

        # 3. Generate AI response
        stage_start = time.perf_counter()

        try:
            responder = get_responder()
            response_content = responder.generate_response(messages)

        except AIProviderError as exc:
            logger.exception("[CHAT] AI response generation failed")

            raise AIServiceUnavailable(
                detail=f"AI response generation failed: {exc}"
            ) from exc

        logger.info(
            "[CHAT] AI response generated | duration=%.2fs",
            time.perf_counter() - stage_start,
        )

        # 4. Save assistant response
        stage_start = time.perf_counter()

        Message.objects.create(
            conversation=conversation,
            role=Message.Role.ASSISTANT,
            content=response_content,
        )

        logger.info(
            "[CHAT] Assistant message saved | duration=%.3fs",
            time.perf_counter() - stage_start,
        )

        logger.info(
            "[CHAT] Message exchange completed | duration=%.2fs",
            time.perf_counter() - total_start,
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
