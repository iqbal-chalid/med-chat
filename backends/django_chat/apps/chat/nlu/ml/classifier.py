from functools import lru_cache
from pathlib import Path

import joblib

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "models" / "intent_classifier.joblib"


@lru_cache(maxsize=1)
def load_model():
    """
    Load the trained intent classification model.

    The model is cached so it is loaded only once
    during the lifetime of the Python process.
    """
    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Trained model not found: {MODEL_PATH}\n" "Please run train.py first."
        )

    return joblib.load(MODEL_PATH)


def predict_intent(text: str) -> dict:
    """
    Predict the intent of a user message.

    Returns:
        {
            "intent": "GREETING",
            "confidence": 0.95,
            "probabilities": {
                "GREETING": 0.95,
                "DATE_TIME": 0.02,
                ...
            }
        }
    """
    if not isinstance(text, str):
        raise TypeError("Input text must be a string.")

    text = text.strip()

    if not text:
        raise ValueError("Input text cannot be empty.")

    model = load_model()

    # Predict the most likely intent.
    predicted_intent = model.predict([text])[0]

    # Get probability estimates for all supported intents.
    probability_values = model.predict_proba([text])[0]

    # Get the intent labels in the same order as probabilities.
    intent_labels = model.classes_

    probabilities = {
        intent: float(probability)
        for intent, probability in zip(
            intent_labels,
            probability_values,
        )
    }

    confidence = probabilities[predicted_intent]

    return {
        "intent": predicted_intent,
        "confidence": float(confidence),
        "probabilities": probabilities,
    }


def main():
    """
    Simple interactive testing interface.
    """
    print("=" * 55)
    print("MEDCHAT - INTENT CLASSIFIER")
    print("Type 'exit' to stop.")
    print("=" * 55)

    while True:
        text = input("\nUser: ").strip()

        if text.lower() in {"exit", "quit"}:
            print("Classifier stopped.")
            break

        if not text:
            continue

        try:
            result = predict_intent(text)

            print(f"\nPredicted intent : {result['intent']}")
            print(f"Confidence       : " f"{result['confidence']:.4f}")

            print("\nIntent probabilities:")

            sorted_probabilities = sorted(
                result["probabilities"].items(),
                key=lambda item: item[1],
                reverse=True,
            )

            for intent, probability in sorted_probabilities:
                print(f"  {intent:<30} {probability:.4f}")

        except Exception as error:
            print(f"Error: {error}")


if __name__ == "__main__":
    main()
