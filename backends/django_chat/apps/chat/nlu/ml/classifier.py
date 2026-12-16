"""Runtime access to the shared multilingual conversation classifier."""

from functools import lru_cache
from pathlib import Path

import joblib

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "models" / "conversation_classifier_multilingual.joblib"
MAX_CONTEXT_TURNS = 6


def build_conversation_text(message: str, context=None) -> str:
    """Use the same dialogue serialization as train.py at inference time."""
    parts = []
    for turn in (context or [])[-MAX_CONTEXT_TURNS:]:
        if not isinstance(turn, dict):
            continue
        role = str(turn.get("role", "")).strip().upper()
        content = turn.get("content", "")
        if role and isinstance(content, str) and content.strip():
            parts.append(f"{role}: {content.strip()}")
    parts.append(f"CURRENT_USER: {message.strip()}")
    return "\n".join(parts)


@lru_cache(maxsize=1)
def load_model():
    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Trained multilingual model not found: {MODEL_PATH}. Run nlu/ml/train.py first."
        )
    return joblib.load(MODEL_PATH)


def predict_intent(text: str, context=None) -> dict:
    if not isinstance(text, str):
        raise TypeError("Input text must be a string.")
    text = text.strip()
    if not text:
        raise ValueError("Input text cannot be empty.")

    model = load_model()
    model_input = build_conversation_text(text, context)
    predicted_intent = model.predict([model_input])[0]
    probability_values = model.predict_proba([model_input])[0]
    probabilities = {
        intent: float(probability)
        for intent, probability in zip(model.classes_, probability_values)
    }
    return {
        "intent": predicted_intent,
        "confidence": probabilities[predicted_intent],
        "probabilities": probabilities,
    }
