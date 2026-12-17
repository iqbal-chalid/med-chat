import logging

from apps.chat.nlu.models import Intent, NLUResult
from apps.chat.nlu.rules import RuleBasedIntentDetector
from apps.chat.nlu.entity_extractors import EntityExtractor
from apps.chat.nlu.ml.classifier import predict_intent

logger = logging.getLogger(__name__)

LIGHT_BLUE = "\033[94m"
YELLOW = "\033[93m"
RESET_COLOR = "\033[0m"


class NLUEngine:
    """Coordinate rule-based intent detection, ML classification,
    and entity extraction.
    """

    ML_CONFIDENCE_THRESHOLD = 0.30

    def __init__(
        self,
        intent_detector=None,
        entity_extractor=None,
        ml_predictor=None,
    ):
        self.intent_detector = intent_detector or RuleBasedIntentDetector()
        self.entity_extractor = entity_extractor or EntityExtractor()
        self.ml_predictor = ml_predictor or predict_intent

    def _classify_with_ml(self, message: str, context=None) -> NLUResult:
        """Classify an unrecognized message using the ML model."""

        try:
            prediction = self.ml_predictor(message, context=context)

            predicted_intent = Intent(prediction["intent"])
            confidence = float(prediction["confidence"])

            if confidence < self.ML_CONFIDENCE_THRESHOLD:
                return NLUResult(
                    intent=Intent.UNKNOWN,
                    confidence=confidence,
                    requires_ai=True,
                )

            if predicted_intent in (
                Intent.GREETING,
                Intent.DATE_TIME,
                Intent.FIND_AVAILABLE_DOCTORS,
                Intent.FIND_NEXT_AVAILABLE_DOCTOR,
            ):
                requires_ai = False
            else:
                requires_ai = True

            return NLUResult(
                intent=predicted_intent,
                confidence=confidence,
                requires_ai=requires_ai,
            )

        except Exception:
            logger.exception(
                "[NLU] ML intent classification failed. "
                "Falling back to AI processing."
            )

            return NLUResult(
                intent=Intent.UNKNOWN,
                confidence=0.0,
                requires_ai=True,
            )

    def process(self, message: str, context=None) -> NLUResult:
        """Process a user message and return structured NLU results."""

        if not isinstance(message, str) or not message.strip():
            logger.warning("[NLU] Empty or invalid message received.")

            return NLUResult(
                intent=Intent.UNKNOWN,
                confidence=0.0,
                entities={},
                requires_ai=True,
            )

        # 1. Rule-based detection.
        result = self.intent_detector.detect(message)

        # 2. ML fallback.
        if result.intent == Intent.UNKNOWN:
            result = self._classify_with_ml(message, context=context)

        # 3. Entity extraction.
        detected_intents = result.detected_intents

        if any(
            intent in detected_intents
            for intent in (
                Intent.FIND_AVAILABLE_DOCTORS,
                Intent.FIND_NEXT_AVAILABLE_DOCTOR,
                Intent.FIND_CLINIC_HOURS,
                Intent.FIND_PHARMACY_HOURS,
                Intent.DATE_TIME,
            )
        ):
            entities = self.entity_extractor.extract(message)
        else:
            entities = {}

        final_result = NLUResult(
            intent=result.intent,
            confidence=result.confidence,
            entities=entities,
            requires_ai=result.requires_ai,
            intents=result.intents,
        )

        intent_name = getattr(
            final_result.intent,
            "value",
            final_result.intent,
        )

        # 4. Colored classification logging.
        logger.info(
            "%s[NLU] Question : %s%s",
            LIGHT_BLUE,
            message,
            RESET_COLOR,
        )

        logger.info(
            "%s[NLU] Intent   : %s%s",
            YELLOW,
            intent_name,
            RESET_COLOR,
        )

        return final_result
