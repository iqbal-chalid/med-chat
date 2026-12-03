from apps.chat.nlu.models import Intent, NLUResult
from apps.chat.nlu.rules import RuleBasedIntentDetector
from apps.chat.nlu.entity_extractors import EntityExtractor


class NLUEngine:
    """Coordinate deterministic intent detection and entity extraction."""

    def __init__(
        self,
        intent_detector=None,
        entity_extractor=None,
    ):
        self.intent_detector = intent_detector or RuleBasedIntentDetector()
        self.entity_extractor = entity_extractor or EntityExtractor()

    def process(self, message: str) -> NLUResult:
        """Process a user message and return structured NLU results."""

        if not isinstance(message, str) or not message.strip():
            return NLUResult(
                intent=Intent.UNKNOWN,
                confidence=0.0,
                entities={},
                requires_ai=True,
            )

        result = self.intent_detector.detect(message)

        # Only extract entities when relevant.
        if result.intent in (
            Intent.FIND_AVAILABLE_DOCTORS,
            Intent.DATE_TIME,
        ):
            entities = self.entity_extractor.extract(message)
        else:
            entities = {}

        return NLUResult(
            intent=result.intent,
            confidence=result.confidence,
            entities=entities,
            requires_ai=result.requires_ai,
        )
