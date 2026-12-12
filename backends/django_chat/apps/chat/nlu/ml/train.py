import argparse
import json
from collections import Counter
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.pipeline import Pipeline

try:
    from colorama import Fore, Style, init
    init(autoreset=True)
except ImportError:
    class Fore:
        GREEN = RED = YELLOW = ""

    class Style:
        RESET_ALL = ""


BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "dataset" / "conversations"
MODEL_DIR = BASE_DIR / "models"
RANDOM_STATE = 42
EXPECTED_ACCURACY = 0.90
TEXT_DISPLAY_LIMIT = 52
SUPPORTED_LANGUAGES = ("en", "id")
EXPECTED_INTENTS = {
    "GREETING",
    "DATE_TIME",
    "FIND_AVAILABLE_DOCTORS",
    "AI_REQUIRED",
    "OUT_OF_CONTEXT",
}


def normalize_text(text):
    return " ".join(text.lower().split())


def build_conversation_text(sample):
    """Convert prior dialogue and the latest user message into classifier input."""
    parts = []
    for turn in sample["context"]:
        role = turn["role"].strip().upper()
        content = turn["content"].strip()
        parts.append(f"{role}: {content}")
    parts.append(f"CURRENT_USER: {sample['message'].strip()}")
    return "\n".join(parts)


def read_json_dataset(path, dataset_name):
    if not path.exists():
        raise FileNotFoundError(f"{dataset_name} not found: {path}")

    with path.open("r", encoding="utf-8") as file:
        samples = json.load(file)

    if not isinstance(samples, list) or not samples:
        raise ValueError(f"{dataset_name} must be a non-empty JSON array.")

    texts, intents, conversation_ids = [], [], []
    required_fields = {"conversation_id", "context", "message", "intent"}

    for index, sample in enumerate(samples, start=1):
        if not isinstance(sample, dict):
            raise ValueError(f"{dataset_name}, item {index} must be an object.")
        missing = required_fields - set(sample)
        if missing:
            raise ValueError(
                f"{dataset_name}, item {index} is missing: {', '.join(sorted(missing))}"
            )

        conversation_id = str(sample["conversation_id"]).strip()
        message = sample["message"]
        context = sample["context"]
        intent = str(sample["intent"]).strip().upper()

        if not conversation_id or not isinstance(message, str) or not message.strip():
            raise ValueError(f"Invalid conversation_id/message in {dataset_name}, item {index}.")
        if not isinstance(context, list):
            raise ValueError(f"Context must be a list in {dataset_name}, item {index}.")

        for turn_number, turn in enumerate(context, start=1):
            if not isinstance(turn, dict) or not {"role", "content"}.issubset(turn):
                raise ValueError(
                    f"Invalid context turn {turn_number} in {dataset_name}, item {index}."
                )
            if not str(turn["role"]).strip() or not isinstance(turn["content"], str):
                raise ValueError(
                    f"Invalid role/content in {dataset_name}, item {index}, turn {turn_number}."
                )

        if intent not in EXPECTED_INTENTS:
            raise ValueError(f"Unexpected intent '{intent}' in {dataset_name}, item {index}.")

        texts.append(build_conversation_text(sample))
        intents.append(intent)
        conversation_ids.append(conversation_id)

    counts = Counter(intents)
    missing_intents = EXPECTED_INTENTS - set(counts)
    if missing_intents:
        raise ValueError(
            f"{dataset_name} is missing intents: {', '.join(sorted(missing_intents))}"
        )

    normalized = [normalize_text(text) for text in texts]
    if len(normalized) != len(set(normalized)):
        raise ValueError(f"Duplicate conversation input found in {dataset_name}.")
    if len(conversation_ids) != len(set(conversation_ids)):
        raise ValueError(f"Duplicate conversation_id found in {dataset_name}.")

    return texts, intents, conversation_ids, counts


def load_datasets(language):
    language_dir = DATASET_DIR / language
    train_data = read_json_dataset(
        language_dir / "conversations.json", f"{language.upper()} training dataset"
    )
    eval_data = read_json_dataset(
        language_dir / "evaluation.json", f"{language.upper()} evaluation dataset"
    )

    train_texts, train_intents, train_ids, train_counts = train_data
    eval_texts, eval_intents, eval_ids, eval_counts = eval_data

    overlap = set(train_ids) & set(eval_ids)
    if overlap:
        raise ValueError(
            "Training/evaluation conversation leakage detected: "
            + ", ".join(sorted(overlap)[:5])
        )

    return train_texts, train_intents, train_counts, eval_texts, eval_intents, eval_counts


def build_model():
    return Pipeline([
        ("tfidf", TfidfVectorizer(
            lowercase=True,
            strip_accents=None,
            ngram_range=(1, 2),
            min_df=1,
            sublinear_tf=True,
        )),
        ("classifier", LogisticRegression(
            max_iter=1500,
            class_weight="balanced",
            random_state=RANDOM_STATE,
        )),
    ])


def shorten(text, limit=TEXT_DISPLAY_LIMIT):
    text = " ".join(text.split())
    return text if len(text) <= limit else text[:limit - 3] + "..."


def print_results_table(texts, expected, predicted, probabilities):
    print("\nEVALUATION RESULTS")
    print("-" * 130)
    print(f"{'#':<4} {'LATEST MESSAGE':<{TEXT_DISPLAY_LIMIT}} {'EXPECTED':<25} {'OUTPUT':<25} {'STATUS':<7} {'CONFIDENCE':>10}")
    print("-" * 130)
    for number, (text, actual, output, probs) in enumerate(
        zip(texts, expected, predicted, probabilities), start=1
    ):
        latest_message = text.split("CURRENT_USER:")[-1].strip()
        passed = actual == output
        color = Fore.GREEN if passed else Fore.RED
        status = "PASS" if passed else "FAIL"
        confidence = max(probs) * 100
        print(
            f"{number:<4} {shorten(latest_message):<{TEXT_DISPLAY_LIMIT}} "
            f"{actual:<25} {output:<25} {color}{status:<7}{Style.RESET_ALL} "
            f"{color}{confidence:>9.2f}%{Style.RESET_ALL}"
        )
    print("-" * 130)


def train_language(language):
    (
        train_texts, train_intents, train_counts,
        eval_texts, eval_intents, eval_counts,
    ) = load_datasets(language)

    print(f"\n{'=' * 65}\nTRAINING CONVERSATION CLASSIFIER: {language.upper()}\n{'=' * 65}")
    print("\nDATASET SUMMARY")
    print(f"Training examples   : {len(train_texts)}")
    print(f"Evaluation examples : {len(eval_texts)}")
    print(f"Total intents       : {len(train_counts)}")

    print("\nTRAINING DISTRIBUTION")
    for intent, count in sorted(train_counts.items()):
        print(f"{intent:<26} {count:>4}")
    print("\nEVALUATION DISTRIBUTION")
    for intent, count in sorted(eval_counts.items()):
        print(f"{intent:<26} {count:>4}")

    model = build_model()
    model.fit(train_texts, train_intents)
    predictions = model.predict(eval_texts)
    probability_rows = model.predict_proba(eval_texts)
    accuracy = accuracy_score(eval_intents, predictions)
    passed_count = sum(a == b for a, b in zip(eval_intents, predictions))

    print("\nMODEL PERFORMANCE")
    accuracy_color = Fore.GREEN if accuracy >= EXPECTED_ACCURACY else Fore.RED
    print(
        f"Accuracy          : {accuracy_color}{accuracy:.2%}{Style.RESET_ALL} "
        f"({passed_count}/{len(eval_texts)} passed)"
    )
    print(f"Expected accuracy : {EXPECTED_ACCURACY:.0%}")
    print_results_table(eval_texts, eval_intents, predictions, probability_rows)

    labels = sorted(EXPECTED_INTENTS)
    print("\nCLASSIFICATION REPORT")
    print(classification_report(eval_intents, predictions, labels=labels, zero_division=0))
    print("CONFUSION MATRIX")
    print(f"Labels: {labels}")
    print(confusion_matrix(eval_intents, predictions, labels=labels))

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    model_path = MODEL_DIR / f"conversation_classifier_{language}.joblib"
    joblib.dump(model, model_path)
    print(f"\nModel saved: {model_path}")

    if accuracy < EXPECTED_ACCURACY:
        print(
            f"\n{Fore.RED}Accuracy is below the expected threshold. "
            "Review errors and improve the training dataset."
            f"{Style.RESET_ALL}"
        )
    else:
        print(f"\n{Fore.GREEN}Expected accuracy threshold achieved.{Style.RESET_ALL}")

    return accuracy


def main():
    parser = argparse.ArgumentParser(
        description="Train MedChat's conversation-based NLU intent classifiers."
    )
    parser.add_argument(
        "--language", choices=["en", "id", "all"], default="all",
        help="Language classifier to train (default: all).",
    )
    args = parser.parse_args()

    languages = SUPPORTED_LANGUAGES if args.language == "all" else (args.language,)
    results = {language: train_language(language) for language in languages}

    if len(results) > 1:
        print("\nTRAINING SUMMARY")
        for language, accuracy in results.items():
            color = Fore.GREEN if accuracy >= EXPECTED_ACCURACY else Fore.RED
            print(f"{language.upper():<8} {color}{accuracy:.2%}{Style.RESET_ALL}")


if __name__ == "__main__":
    main()
