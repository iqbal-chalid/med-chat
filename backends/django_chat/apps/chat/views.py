import logging
import time

from datetime import timedelta

from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from rest_framework.exceptions import APIException, ValidationError
from rest_framework.response import Response
from rest_framework.generics import (
    ListCreateAPIView,
    RetrieveUpdateDestroyAPIView,
)
from rest_framework.permissions import IsAuthenticated

from .models import Conversation, ConversationSequence, Message
from .serializers import ConversationSerializer, MessageSerializer
from .responders import AIProviderError, get_responder
from .coordination.coordinator import ConversationCoordinator
from apps.healthcare.booking_serializers import AppointmentSerializer
from apps.healthcare.models import Appointment
from rest_framework.views import APIView
from rest_framework import status
import json
import re

logger = logging.getLogger(__name__)

LOG_SEPARATOR = "-" * 58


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
    PROCESSING_LEASE = timedelta(minutes=5)

    def get_queryset(self):
        return Message.objects.filter(
            conversation__account=self.request.user,
            conversation_id=self.kwargs["conversation_id"],
        )

    def create(self, request, *args, **kwargs):
        request_start = time.perf_counter()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        role = serializer.validated_data.get("role")
        if role != Message.Role.USER:
            raise ValidationError({"role": "Only USER messages can be submitted."})

        client_message_id = serializer.validated_data.get("client_message_id")
        content = serializer.validated_data.get("content", "")
        is_new_message = False

        try:
            # Locking the conversation serializes submissions for the same
            # conversation on databases that support SELECT ... FOR UPDATE.
            with transaction.atomic():
                conversation = get_object_or_404(
                    Conversation.objects.select_for_update(),
                    pk=self.kwargs["conversation_id"],
                    account=request.user,
                )

                now = timezone.now()
                existing = None

                if client_message_id is not None:
                    existing = Message.objects.filter(
                        conversation=conversation,
                        client_message_id=client_message_id,
                    ).first()

                if existing is not None:
                    if (
                        existing.content != content
                        or existing.role != role
                        or existing.payload != serializer.validated_data.get("payload")
                    ):
                        return Response(
                            {
                                "detail": (
                                    "This client_message_id has already been "
                                    "used with a different message payload."
                                )
                            },
                            status=409,
                        )

                    lease_expired = (
                        existing.processing_started_at is None
                        or existing.processing_started_at < now - self.PROCESSING_LEASE
                    )

                    if existing.processing_status == Message.ProcessingStatus.COMPLETED:
                        return Response(
                            self.get_serializer(existing).data,
                            status=200,
                        )

                    if (
                        existing.processing_status
                        == Message.ProcessingStatus.PROCESSING
                        and not lease_expired
                    ):
                        return Response(
                            self.get_serializer(existing).data,
                            status=202,
                        )

                    # FAILED messages and abandoned PROCESSING messages can be
                    # safely retried using the same client UUID.
                    existing.processing_status = Message.ProcessingStatus.PROCESSING
                    existing.processing_started_at = now
                    existing.save(
                        update_fields=[
                            "processing_status",
                            "processing_started_at",
                        ]
                    )

                    user_message = existing

                else:
                    has_previous_user_message = Message.objects.filter(
                        conversation=conversation,
                        role=Message.Role.USER,
                    ).exists()

                    user_message = serializer.save(
                        conversation=conversation,
                        processing_status=Message.ProcessingStatus.PROCESSING,
                        processing_started_at=now,
                    )
                    is_new_message = True

                    if not has_previous_user_message:
                        title = user_message.content.strip()[:255]
                        conversation.title = title or self.DEFAULT_TITLE

                    conversation.updated_at = now
                    conversation.save(update_fields=["title", "updated_at"])

        except IntegrityError:
            # The unique constraint is the final concurrency guard. This path
            # is particularly relevant on databases without row-level locks.
            if client_message_id is None:
                raise

            existing = Message.objects.filter(
                conversation_id=self.kwargs["conversation_id"],
                conversation__account=request.user,
                client_message_id=client_message_id,
            ).first()

            if existing is None:
                raise

            if (
                existing.content != content
                or existing.role != role
                or existing.payload != serializer.validated_data.get("payload")
            ):
                return Response(
                    {"detail": "Idempotency key payload mismatch."},
                    status=409,
                )

            return Response(
                self.get_serializer(existing).data,
                status=(
                    200
                    if existing.processing_status == Message.ProcessingStatus.COMPLETED
                    else 202
                ),
            )

        # Do not log healthcare message contents. Use metadata only.
        logger.info(
            "[CHAT] Message accepted | conversation=%s | message=%s | new=%s",
            conversation.id,
            user_message.id,
            is_new_message,
        )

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

        response_source = {"value": "NLU"}

        def tracked_responder_factory():
            logger.info(
                "[CHAT] [NLU] No response handler matched | Escalating to AI..."
            )
            response_source["value"] = "AI"
            return get_responder()

        try:
            # Opening separator for this conversation request.
            logger.info(LOG_SEPARATOR)

            coordinator = ConversationCoordinator(
                responder_factory=tracked_responder_factory,
                user_name=getattr(request.user, "full_name", ""),
            )

            # Restore any pending conversational workflow from the database.
            response_content = coordinator.process(
                messages,
                pending_action=conversation.pending_action,
            )
            # Doctor portraits embedded in chat Markdown must use absolute URLs
            # so Android/iOS clients can load Django media files.
            response_content = re.sub(
                r'(!\[[^\]]*\]\()(/[^)]+)(\))',
                lambda match: (
                    match.group(1)
                    + request.build_absolute_uri(match.group(2))
                    + match.group(3)
                ),
                response_content,
            )

            if "[[MEDCHAT_CANCEL_APPOINTMENTS]]" in response_content:
                response_content = response_content.replace(
                    "[[MEDCHAT_CANCEL_APPOINTMENTS]]", ""
                ).strip()
                appointments = Appointment.objects.filter(
                    account=request.user,
                    status=Appointment.Status.CONFIRMED,
                    appointment_date__gte=timezone.localdate(),
                ).select_related(
                    "assignment__doctor",
                    "assignment__facility",
                    "assignment__specialty",
                ).order_by("appointment_date", "start_time")
                appointment_data = AppointmentSerializer(
                    appointments, many=True
                ).data
                response_content += "\n\n[[MEDCHAT_CANCEL_OPTIONS:" + json.dumps(
                    list(appointment_data), default=str, separators=(",", ":")
                ) + "]]"
                if not appointment_data:
                    response_content = (
                        "Anda belum memiliki appointment aktif untuk dibatalkan."
                        if coordinator._is_indonesian(content)
                        else "You don't have any active appointments to cancel."
                    )
            with transaction.atomic():
                Message.objects.create(
                    conversation=conversation,
                    role=Message.Role.ASSISTANT,
                    content=response_content,
                    reply_to=user_message,
                )

                user_message.processing_status = Message.ProcessingStatus.COMPLETED
                user_message.processing_started_at = None
                user_message.save(
                    update_fields=[
                        "processing_status",
                        "processing_started_at",
                    ]
                )

                # Persist the coordinator's updated conversational state.
                conversation.pending_action = coordinator.pending_action
                conversation.updated_at = timezone.now()
                conversation.save(
                    update_fields=[
                        "pending_action",
                        "updated_at",
                    ]
                )

        except AIProviderError as exc:
            Message.objects.filter(pk=user_message.pk).update(
                processing_status=Message.ProcessingStatus.FAILED,
                processing_started_at=None,
            )
            logger.exception("[CHAT] AI response generation failed")
            raise AIServiceUnavailable(
                detail=f"AI response generation failed: {exc}"
            ) from exc

        except Exception:
            Message.objects.filter(pk=user_message.pk).update(
                processing_status=Message.ProcessingStatus.FAILED,
                processing_started_at=None,
            )
            raise

        finally:
            logger.info(
                "[CHAT] Request finished | duration=%.2fs",
                time.perf_counter() - request_start,
            )

        user_message.refresh_from_db()

        logger.info(
            "[CHAT] [%s] Reply in %.2f secs",
            response_source["value"],
            time.perf_counter() - request_start,
        )

        # Closing separator after the reply log.
        logger.info(LOG_SEPARATOR)

        return Response(
            self.get_serializer(user_message).data,
            status=201 if is_new_message else 200,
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


class ConversationAppointmentEventView(APIView):
    """Persist a booking/cancellation information card in a conversation."""
    permission_classes = [IsAuthenticated]

    def post(self, request, conversation_id):
        conversation = get_object_or_404(
            Conversation, pk=conversation_id, account=request.user
        )
        event_type = str(request.data.get("event_type", "")).upper()
        appointment_id = request.data.get("appointment_id")
        if event_type not in {"BOOKED", "CANCELLED"} or not appointment_id:
            raise ValidationError({"detail": "event_type and appointment_id are required."})

        appointment = get_object_or_404(
            Appointment.objects.select_related(
                "assignment__doctor", "assignment__facility", "assignment__specialty"
            ),
            pk=appointment_id,
            account=request.user,
        )
        if event_type == "BOOKED" and appointment.status != Appointment.Status.CONFIRMED:
            raise ValidationError({"detail": "Only confirmed appointments can be shown as booked."})
        if event_type == "CANCELLED" and appointment.status != Appointment.Status.CANCELLED:
            raise ValidationError({"detail": "The appointment has not been cancelled."})

        data = AppointmentSerializer(appointment).data
        marker = "[[MEDCHAT_APPOINTMENT_CARD:" + json.dumps(
            {"event": event_type, "appointment": data},
            default=str,
            separators=(",", ":"),
        ) + "]]"
        if event_type == "BOOKED":
            content = "Appointment booked successfully.\n\n" + marker
        else:
            content = "Appointment cancellation confirmed.\n\n" + marker

        # Make retries idempotent: the same appointment event must not create
        # duplicate cards if the client retries after a network timeout.
        message = conversation.messages.filter(content__contains=marker).first()
        if message is None:
            latest_user_message = conversation.messages.filter(
                role=Message.Role.USER
            ).order_by("-created_at", "-id").first()
            message = Message.objects.create(
                conversation=conversation,
                role=Message.Role.ASSISTANT,
                content=content,
                reply_to=latest_user_message,
            )
        return Response(MessageSerializer(message).data, status=status.HTTP_201_CREATED)
