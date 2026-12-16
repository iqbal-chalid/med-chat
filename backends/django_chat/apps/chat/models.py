import uuid

from django.db import models
from django.db.models import Q


class ConversationSequence(models.Model):
    account = models.OneToOneField(
        "accounts.Account",
        on_delete=models.CASCADE,
        related_name="conversation_sequence",
    )

    next_session_number = models.PositiveIntegerField(default=1)

    def __str__(self):
        return f"{self.account_id}: next #{self.next_session_number}"


class Conversation(models.Model):

    class Meta:
        ordering = ["-updated_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["account", "session_number"],
                name="unique_account_conversation_session",
            ),
        ]

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    account = models.ForeignKey(
        "accounts.Account",
        on_delete=models.CASCADE,
        related_name="conversations",
        null=True,
    )

    title = models.CharField(
        max_length=255,
        blank=True,
    )

    # Nullable temporarily so existing conversations can be backfilled safely.
    session_number = models.PositiveIntegerField(
        null=True,
        blank=True,
    )

    # Stores incomplete conversational workflows, such as doctor searches.
    pending_action = models.JSONField(
        null=True,
        blank=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title or str(self.id)


class Message(models.Model):

    class Meta:
        ordering = ["created_at"]
        indexes = [
            models.Index(
                fields=["conversation", "created_at"],
                name="chat_messag_convers_3154fc_idx",
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["conversation", "client_message_id"],
                condition=Q(client_message_id__isnull=False),
                name="unique_client_message_per_conversation",
            ),
        ]

    class Role(models.TextChoices):
        USER = "USER", "User"
        ASSISTANT = "ASSISTANT", "Assistant"
        SYSTEM = "SYSTEM", "System"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name="messages",
    )

    # For ASSISTANT messages, identifies the USER message being answered.
    # SET_NULL preserves the transcript if the referenced message is deleted.
    reply_to = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="replies",
    )

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
    )

    content = models.TextField(blank=True)

    # Client-generated UUID used to make message submission idempotent.
    # Nullable for historical messages and older API clients.
    client_message_id = models.UUIDField(
        null=True,
        blank=True,
        editable=False,
    )

    class ProcessingStatus(models.TextChoices):
        PROCESSING = "PROCESSING", "Processing"
        COMPLETED = "COMPLETED", "Completed"
        FAILED = "FAILED", "Failed"

    # Only USER messages use this lifecycle. Historical messages default to
    # COMPLETED so existing transcripts remain readable.
    processing_status = models.CharField(
        max_length=20,
        choices=ProcessingStatus.choices,
        default=ProcessingStatus.COMPLETED,
    )

    processing_started_at = models.DateTimeField(null=True, blank=True)

    payload = models.JSONField(
        null=True,
        blank=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.role} - {self.conversation_id}"
