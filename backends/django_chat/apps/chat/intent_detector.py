import re
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class IntentDetection:
    """Result returned by the rule-based intent detector."""

    intent: str | None
    confidence: float
    requires_ai: bool
    entities: dict[str, Any] = field(default_factory=dict)


class RuleBasedIntentDetector:
    """Detect clearly recognizable user intents without AI inference.

    Stage 1 recognizes deterministic intents using Python rules. Messages
    that are not confidently recognized are left for Stage 2 (AI analysis).
    """

    GREETING_PATTERNS = (
        re.compile(r"^(halo|hai|hi|hello|hey)$"),
        re.compile(r"^(halo|hai|hi|hello|hey)\s+medchat$"),
        re.compile(r"^selamat\s+(pagi|siang|sore|malam)$"),
    )

    @staticmethod
    def _normalize(message: str) -> str:
        """Normalize whitespace, case, and trailing punctuation."""

        normalized = message.strip().lower()
        normalized = re.sub(r"[.!?,;:]+$", "", normalized)
        return re.sub(r"\s+", " ", normalized)

    def detect(self, message: str) -> IntentDetection:
        """Return a deterministic intent match or defer to AI analysis."""

        if not isinstance(message, str) or not message.strip():
            return IntentDetection(
                intent=None,
                confidence=0.0,
                requires_ai=True,
            )

        normalized = self._normalize(message)

        # Only classify a message as a greeting when the entire message
        # matches. For example, "Halo, saya mau booking dokter" must not
        # be swallowed by the greeting handler.
        for pattern in self.GREETING_PATTERNS:
            if pattern.fullmatch(normalized):
                return IntentDetection(
                    intent="GREETING",
                    confidence=1.0,
                    requires_ai=False,
                )

        return IntentDetection(
            intent=None,
            confidence=0.0,
            requires_ai=True,
        )
