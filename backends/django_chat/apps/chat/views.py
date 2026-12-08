import logging
import time

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from rest_framework.exceptions import APIException, ValidationError
from rest_framework.generics import (
    ListCreateAPIView,
    RetrieveUpdateDestroyAPIView,
)
from rest_framework.permissions import IsAuthenticated

from .models import Conversation, ConversationSequence, Message
from .serializers import ConversationSerializer, MessageSerializer
from .responders import AIProviderError, get_responder
from .coordination.coordinator import ConversationCoordinator

logger = logging.getLogger(__name__)


class AIServiceUnavailable(APIException):
    status_code = 503
    default_detail = "AI service is temporarily unavailable."
    default_code = "ai_service_unavailable"


class ConversationListCreateView(ListCreateAPIView):
    serializer_class = ConversationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Conversation.objects.filter(account=self.request.user)

    def perform_create(self, serializer):
        account_model = type(self.request.user)

        with transaction.atomic():
            account = account_model.objects.select_for_update().get(
                pk=self.request.user.pk
            )

            sequence, _ = ConversationSequence.objects.get_or_create(
                account=account,
            )

            session_number = sequence.next_session_number

            serializer.save(
                account=account,
                session_number=session_number,
            )

            sequence.next_session_number = session_number + 1
            sequence.save(update_fields=["next_session_number"])


class ConversationDetailView(RetrieveUpdateDestroyAPIView):
    serializer_class = ConversationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Conversation.objects.filter(account=self.request.user)


class MessageListCreateView(ListCreateAPIView):
    serializer_class = MessageSerializer
    permission_classes = [IsAuthenticated]

    HISTORY_LIMIT = 20
    DEFAULT_TITLE = "New conversation"

    def create(self, request, *args, **kwargs):
        request_start = time.perf_counter()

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

        # 1. Save user message and generate title if this is the first one.
        with transaction.atomic():
            conversation = get_object_or_404(
                Conversation.objects.select_for_update(),
                pk=self.kwargs["conversation_id"],
                account=self.request.user,
            )

            has_previous_user_message = Message.objects.filter(
                conversation=conversation,
                role=Message.Role.USER,
            ).exists()

            user_message = serializer.save(conversation=conversation)

            if not has_previous_user_message:
                title = user_message.content.strip()[:255]
                conversation.title = title or self.DEFAULT_TITLE

            conversation.updated_at = timezone.now()

            conversation.save(
                update_fields=["title", "updated_at"],
            )

        # Log the user's actual question.
        logger.info(
            "[CHAT] ------- Question : %s",
            user_message.content,
        )

        # 2. Retrieve conversation history.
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

        # 3. Coordinate the response.
        # The responder factory is called only when AI processing is needed.
        response_source = {"value": "NLU"}

        def tracked_responder_factory():
            logger.info(
                "[CHAT] [NLU] No response handler matched | " "Escalating to AI..."
            )

            response_source["value"] = "AI"

            return get_responder()

        try:
            coordinator = ConversationCoordinator(
                responder_factory=tracked_responder_factory,
            )

            response_content = coordinator.process(messages)

        except AIProviderError as exc:
            logger.exception("[CHAT] AI response generation failed")

            raise AIServiceUnavailable(
                detail=f"AI response generation failed: {exc}"
            ) from exc

        # 4. Save assistant response and update conversation activity.
        with transaction.atomic():
            Message.objects.create(
                conversation=conversation,
                role=Message.Role.ASSISTANT,
                content=response_content,
            )

            conversation.updated_at = timezone.now()

            conversation.save(update_fields=["updated_at"])

        # Log the final response source and total processing time.
        logger.info(
            "[CHAT] [%s] Reply in %.2f secs",
            response_source["value"],
            time.perf_counter() - total_start,
        )


class MessageDetailView(RetrieveUpdateDestroyAPIView):
    serializer_class = MessageSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Message.objects.filter(conversation__account=self.request.user)

    def perform_update(self, serializer):
        message = serializer.instance

        if message.role != Message.Role.USER:
            raise ValidationError({"detail": "Only USER messages can be edited."})

        requested_role = serializer.validated_data.get(
            "role",
            message.role,
        )

        if requested_role != Message.Role.USER:
            raise ValidationError(
                {"role": "Message roles cannot be changed by clients."}
            )

        serializer.save(role=Message.Role.USER)
