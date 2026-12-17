
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class Intent(StrEnum):
    """Supported MedChat conversation intents."""

    GREETING = "GREETING"
    DATE_TIME = "DATE_TIME"
    FIND_AVAILABLE_DOCTORS = "FIND_AVAILABLE_DOCTORS"
    FIND_NEXT_AVAILABLE_DOCTOR = "FIND_NEXT_AVAILABLE_DOCTOR"
    FIND_CLINIC_HOURS = "FIND_CLINIC_HOURS"
    FIND_PHARMACY_HOURS = "FIND_PHARMACY_HOURS"

    # Machine-learning classifications
    AI_REQUIRED = "AI_REQUIRED"
    OUT_OF_CONTEXT = "OUT_OF_CONTEXT"

    # Additional NLU classifications
    OUT_OF_SCOPE_MEDICAL = "OUT_OF_SCOPE_MEDICAL"
    GENERAL_CONVERSATION = "GENERAL_CONVERSATION"
    UNKNOWN = "UNKNOWN"


@dataclass(frozen=True)
class NLUResult:
    """Structured result produced by the NLU engine."""

    intent: Intent
    confidence: float
    entities: dict[str, Any] = field(default_factory=dict)
    requires_ai: bool = True
    intents: tuple[Intent, ...] = ()

    def __post_init__(self):
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("Confidence must be between 0.0 and 1.0.")

        if not isinstance(self.entities, dict):
            raise TypeError("Entities must be a dictionary.")

        if not isinstance(self.intents, tuple):
            raise TypeError("Intents must be a tuple.")

    @property
    def detected_intents(self) -> tuple[Intent, ...]:
        """Return all detected intents, preserving legacy single-intent results."""
        return self.intents or (self.intent,)
