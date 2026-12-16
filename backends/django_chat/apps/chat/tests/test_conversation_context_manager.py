from datetime import datetime, timedelta, timezone
from unittest import TestCase

from apps.chat.coordination.context_manager import ConversationContextManager
from apps.chat.nlu.models import Intent


class ConversationContextManagerTests(TestCase):
    def setUp(self):
        self.manager = ConversationContextManager()
        self.now = datetime(2026, 12, 16, 8, 0, tzinfo=timezone.utc)

    def test_follow_up_retains_existing_entities_and_updates_only_explicit_values(self):
        existing = {
            "intent": Intent.FIND_AVAILABLE_DOCTORS,
            "entities": {"specialty": "Cardiology", "date": "2026-12-21"},
            "updated_at": self.now.isoformat(),
        }

        resolved, operation = self.manager.resolve(
            existing,
            entities={"date": "2026-12-25", "specialty": None},
            message="Kalau Jumat?",
            now=self.now + timedelta(minutes=1),
        )

        self.assertEqual(operation, "continue")
        self.assertEqual(resolved["entities"], {
            "specialty": "Cardiology", "date": "2026-12-25"
        })
        self.assertEqual(resolved["entity_provenance"]["date"], "current_message")

    def test_new_task_switches_context_and_does_not_leak_entities(self):
        existing = {
            "intent": Intent.FIND_AVAILABLE_DOCTORS,
            "entities": {"specialty": "Cardiology", "date": "2026-12-21"},
            "updated_at": self.now.isoformat(),
        }

        resolved, operation = self.manager.resolve(
            existing,
            incoming_intent=Intent.FIND_PHARMACY_HOURS,
            entities={},
            message="Apotek buka jam berapa?",
            now=self.now + timedelta(minutes=1),
        )

        self.assertEqual(operation, "switch")
        self.assertEqual(resolved["intent"], Intent.FIND_PHARMACY_HOURS)
        self.assertEqual(resolved["entities"], {})

    def test_explicit_reset_clears_context(self):
        resolved, operation = self.manager.resolve(
            {"intent": Intent.FIND_AVAILABLE_DOCTORS, "entities": {}},
            message="Saya mau tanya hal lain",
            now=self.now,
        )
        self.assertIsNone(resolved)
        self.assertEqual(operation, "reset")

    def test_expired_context_is_not_reused(self):
        existing = {
            "intent": Intent.FIND_AVAILABLE_DOCTORS,
            "entities": {"specialty": "Cardiology"},
            "updated_at": (self.now - timedelta(hours=1)).isoformat(),
        }
        resolved, operation = self.manager.resolve(
            existing,
            entities={"date": "2026-12-25"},
            message="Kalau Jumat?",
            now=self.now,
        )
        self.assertIsNone(resolved)
        self.assertEqual(operation, "expired")

    def test_legacy_context_without_timestamp_remains_compatible(self):
        existing = {
            "intent": Intent.FIND_AVAILABLE_DOCTORS,
            "entities": {"specialty": "Cardiology"},
        }
        resolved, operation = self.manager.resolve(
            existing,
            entities={"date": "2026-12-25"},
            message="Kalau Jumat?",
            now=self.now,
        )
        self.assertEqual(operation, "continue")
        self.assertEqual(resolved["entities"]["specialty"], "Cardiology")
        self.assertEqual(resolved["entities"]["date"], "2026-12-25")
