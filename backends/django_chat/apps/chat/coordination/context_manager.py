"""Generic, persistence-friendly conversation task context resolution."""

from copy import deepcopy
from datetime import datetime, timedelta, timezone as dt_timezone


class ConversationContextManager:
    """Resolve task continuation, updates, switches, resets, and expiration.

    The manager is deliberately domain-light: task identifiers and entity names
    are data supplied by the NLU/domain layer, not hard-coded business logic.
    Its output remains JSON-serializable for Conversation.pending_action.
    """

    DEFAULT_TTL = timedelta(minutes=30)
    RESET_PHRASES = (
        "saya mau tanya hal lain",
        "mau tanya hal lain",
        "ganti topik",
        "mulai dari awal",
        "reset percakapan",
        "cancel this",
        "start over",
        "change the subject",
    )
    FOLLOW_UP_MARKERS = (
        "kalau", "kalo", "bagaimana kalau", "terus", "yang", "hari ",
        "besok", "lusa", "jumat", "senin", "selasa", "rabu", "kamis",
        "sabtu", "minggu", "pagi", "siang", "sore", "malam",
        "kapan adanya", "kapan tersedia", "what about", "how about",
        "and on", "next available",
    )

    def __init__(self, ttl=None):
        self.ttl = ttl or self.DEFAULT_TTL

    @staticmethod
    def _intent_value(intent):
        return getattr(intent, "value", intent) if intent is not None else None

    @staticmethod
    def _timestamp(value):
        if not value:
            return None
        try:
            parsed = datetime.fromisoformat(value)
        except (TypeError, ValueError):
            return None
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt_timezone.utc)
        return parsed

    def is_expired(self, context, now=None):
        if not context:
            return False
        updated_at = self._timestamp(context.get("updated_at"))
        if updated_at is None:
            # Legacy pending_action records have no timestamp. Keep them
            # compatible; the first successful resolution will timestamp them.
            return False
        now = now or datetime.now(dt_timezone.utc)
        if now.tzinfo is None:
            now = now.replace(tzinfo=dt_timezone.utc)
        return now - updated_at > self.ttl

    @classmethod
    def is_explicit_reset(cls, message):
        normalized = " ".join((message or "").lower().split())
        return any(phrase in normalized for phrase in cls.RESET_PHRASES)

    @classmethod
    def is_follow_up(cls, message):
        normalized = " ".join((message or "").lower().split())
        return any(marker in normalized for marker in cls.FOLLOW_UP_MARKERS)

    @staticmethod
    def merge_entities(existing, incoming):
        """Merge only explicitly extracted non-null values."""
        merged = dict(existing or {})
        provenance = {}
        for key, value in (incoming or {}).items():
            if value is not None:
                merged[key] = value
                provenance[key] = "current_message"
        return merged, provenance

    def resolve(self, current_context, incoming_intent=None, entities=None,
                message="", now=None):
        """Return (resolved_context, operation) for the latest user message."""
        now = now or datetime.now(dt_timezone.utc)
        if now.tzinfo is None:
            now = now.replace(tzinfo=dt_timezone.utc)
        timestamp = now.isoformat()

        if self.is_explicit_reset(message):
            return None, "reset"

        current = deepcopy(current_context) if current_context else None
        if current and self.is_expired(current, now=now):
            current = None
            operation = "expired"
        else:
            operation = "new"

        intent_value = self._intent_value(incoming_intent)
        current_intent = self._intent_value(current.get("intent")) if current else None

        # A recognized task always wins over an unrelated active task.
        if intent_value:
            if current is None or current_intent != intent_value:
                context = {
                    "intent": intent_value,
                    "entities": {},
                    "awaiting": None,
                    "status": "active",
                    "created_at": timestamp,
                    "updated_at": timestamp,
                    "entity_provenance": {},
                }
                operation = "switch" if current_intent else "new"
            else:
                context = current
                operation = "continue"
        elif current and self.is_follow_up(message):
            context = current
            operation = "continue"
        else:
            return current, operation if current is None else "unresolved"

        merged, changed = self.merge_entities(context.get("entities"), entities)
        context["entities"] = merged
        provenance = dict(context.get("entity_provenance") or {})
        provenance.update(changed)
        context["entity_provenance"] = provenance
        context["updated_at"] = timestamp
        return context, operation
