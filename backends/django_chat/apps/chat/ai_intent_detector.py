import json
import re
from collections.abc import Callable

INTENT_DETECTION_PROMPT = """
You are an intent detection component for MedChat.

Analyze the complete conversation and identify the user's actual intent.
Understand Indonesian and English, including natural and informal language.

Return ONLY valid JSON. Do not use Markdown or code fences.

Supported intents:

1. OUT_OF_SCOPE_MEDICAL
   The user is asking for medical advice, diagnosis, treatment,
   medication recommendations, or interpretation of symptoms.

2. FIND_AVAILABLE_DOCTORS
   The user is asking which doctors are available, working,
   or practicing on a particular date.

3. OTHER
   The message does not clearly match either supported intent.

Return this JSON structure:

{
    "intent": "OUT_OF_SCOPE_MEDICAL",
    "confidence": 0.98,
    "entities": {
        "symptom": "headache",
        "duration": "since yesterday",
        "specialty": null,
        "date": null,
        "facility_id": null
    }
}

Classification rules:

- Classify based on meaning, not individual keywords.
- A symptom mentioned in a doctor availability or appointment
  request does not automatically mean OUT_OF_SCOPE_MEDICAL.
- Asking what to do about a symptom is OUT_OF_SCOPE_MEDICAL.
- Asking for a diagnosis or medication is OUT_OF_SCOPE_MEDICAL.
- Asking to find an available doctor is FIND_AVAILABLE_DOCTORS.
- Do not invent dates, specialties, symptoms, or facility IDs.
- Use null for entities that cannot be determined.
- Confidence must be a number between 0 and 1.
- If uncertain, use OTHER with an appropriately low confidence.
- Preserve the meaning of the user's original language.

Return exactly one JSON object.
"""


class AIIntentDetector:
    """Use an AI provider to interpret user messages into structured intents."""

    ALLOWED_INTENTS = {
        "OUT_OF_SCOPE_MEDICAL",
        "FIND_AVAILABLE_DOCTORS",
        "OTHER",
    }

    ENTITY_FIELDS = {
        "symptom",
        "duration",
        "specialty",
        "date",
        "facility_id",
    }

    def __init__(
        self,
        request_completion: Callable[[list[dict[str, str]]], str],
    ):
        """
        Args:
            request_completion:
                A callable that sends messages to the configured AI provider
                and returns its text response.
        """
        self.request_completion = request_completion

    def detect(
        self,
        messages: list[dict[str, str]],
        datetime_context: str = "",
    ) -> dict | None:
        """
        Detect the user's intent.

        Returns:
            A validated intent dictionary, or None if the AI response
            cannot be parsed or does not match the expected schema.
        """

        if not messages:
            return None

        detection_messages = [
            {
                "role": "system",
                "content": INTENT_DETECTION_PROMPT,
            },
        ]

        if datetime_context:
            detection_messages.append(
                {
                    "role": "system",
                    "content": datetime_context,
                }
            )

        detection_messages.extend(messages)

        content = self.request_completion(detection_messages)

        return self._parse_result(content)

    def _parse_result(self, content: str) -> dict | None:
        """Parse and validate the AI-generated JSON."""

        if not isinstance(content, str) or not content.strip():
            return None

        content = re.sub(
            r"^```(?:json)?\s*|\s*```$",
            "",
            content.strip(),
            flags=re.IGNORECASE,
        )

        try:
            result = json.loads(content)
        except json.JSONDecodeError:
            return None

        if not isinstance(result, dict):
            return None

        intent = result.get("intent")
        confidence = result.get("confidence")
        entities = result.get("entities")

        if intent not in self.ALLOWED_INTENTS:
            return None

        # bool is a subclass of int in Python, so explicitly reject it.
        if isinstance(confidence, bool) or not isinstance(
            confidence,
            (int, float),
        ):
            return None

        if not 0 <= confidence <= 1:
            return None

        if not isinstance(entities, dict):
            return None

        validated_entities = {
            field: entities.get(field) for field in self.ENTITY_FIELDS
        }

        return {
            "intent": intent,
            "confidence": float(confidence),
            "entities": validated_entities,
        }
