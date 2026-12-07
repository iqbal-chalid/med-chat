import csv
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
DATASET_DIR = BASE_DIR / "dataset"
TRAIN_DATASET_PATH = DATASET_DIR / "intents.csv"
EVALUATION_DATASET_PATH = DATASET_DIR / "evaluation.csv"
MODEL_DIR = BASE_DIR / "models"
MODEL_PATH = MODEL_DIR / "intent_classifier.joblib"

RANDOM_STATE = 42
EXPECTED_ACCURACY = 0.90
TEXT_DISPLAY_LIMIT = 42

EXPECTED_INTENTS = {
    "GREETING",
    "DATE_TIME",
    "FIND_AVAILABLE_DOCTORS",
    "AI_REQUIRED",
    "OUT_OF_CONTEXT",
}


def normalize_text(text):
    return " ".join(text.lower().split())


def read_csv_dataset(path, dataset_name):
    if not path.exists():
        raise FileNotFoundError(f"{dataset_name} not found: {path}")

    texts, intents = [], []
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        required_columns = {"text", "intent"}

        if not reader.fieldnames or not required_columns.issubset(reader.fieldnames):
            raise ValueError(
                f"{dataset_name} must contain 'text' and 'intent' columns."
            )

        for row_number, row in enumerate(reader, start=2):
            text = (row.get("text") or "").strip()
            intent = (row.get("intent") or "").strip().upper()
            if not text or not intent:
                raise ValueError(
                    f"Empty text or intent in {dataset_name}, CSV row {row_number}."
                )
            texts.append(text)
            intents.append(intent)

    if not texts:
        raise ValueError(f"{dataset_name} is empty.")

    counts = Counter(intents)
    missing = EXPECTED_INTENTS - set(counts)
    unexpected = set(counts) - EXPECTED_INTENTS

    if missing:
        raise ValueError(
            f"{dataset_name} is missing intent classes: {', '.join(sorted(missing))}"
        )
    if unexpected:
        raise ValueError(
            f"{dataset_name} has unexpected intent classes: "
            f"{', '.join(sorted(unexpected))}"
        )

    normalized = [normalize_text(text) for text in texts]
    if len(normalized) != len(set(normalized)):
        raise ValueError(f"Duplicate text found in {dataset_name}.")

    return texts, intents, counts


def load_datasets():
    train_texts, train_intents, train_counts = read_csv_dataset(
        TRAIN_DATASET_PATH, "Training dataset"
    )
    eval_texts, eval_intents, eval_counts = read_csv_dataset(
        EVALUATION_DATASET_PATH, "Evaluation dataset"
    )

    overlap = (
        {normalize_text(text) for text in train_texts}
        & {normalize_text(text) for text in eval_texts}
    )
    if overlap:
        examples = "; ".join(sorted(overlap)[:5])
        raise ValueError(
            "Training/evaluation leakage detected. Text appears in both files: "
            + examples
        )

    return (
        train_texts, train_intents, train_counts,
        eval_texts, eval_intents, eval_counts,
    )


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
            max_iter=1000,
            random_state=RANDOM_STATE,
        )),
    ])


def shorten(text, limit=TEXT_DISPLAY_LIMIT):
    text = " ".join(text.split())
    return text if len(text) <= limit else text[:limit - 3] + "..."


def print_results_table(texts, expected_intents, predictions, probability_rows):
    widths = {
        "#": 3, "TEXT": TEXT_DISPLAY_LIMIT, "EXPECTED": 22,
        "OUTPUT": 22, "STATUS": 6, "CONFIDENCE": 10,
    }
    header = (
        f"{'#':<{widths['#']}}  "
        f"{'TEXT':<{widths['TEXT']}}  "
        f"{'EXPECTED':<{widths['EXPECTED']}}  "
        f"{'OUTPUT':<{widths['OUTPUT']}}  "
        f"{'STATUS':<{widths['STATUS']}}  "
        f"{'CONFIDENCE':>{widths['CONFIDENCE']}}"
    )
    separator = "-" * len(header)

    print("\nEVALUATION RESULTS")
    print(separator)
    print(header)
    print(separator)

    for number, (text, expected, output, probability_row) in enumerate(
        zip(texts, expected_intents, predictions, probability_rows), start=1
    ):
        confidence = max(probability_row) * 100
        passed = expected == output
        color = Fore.GREEN if passed else Fore.RED
        status = "PASS" if passed else "FAIL"
        print(
            f"{number:<{widths['#']}}  "
            f"{shorten(text):<{widths['TEXT']}}  "
            f"{expected:<{widths['EXPECTED']}}  "
            f"{output:<{widths['OUTPUT']}}  "
            f"{color}{status:<{widths['STATUS']}}{Style.RESET_ALL}  "
            f"{color}{confidence:>{widths['CONFIDENCE']}.2f}%{Style.RESET_ALL}"
        )

    print(separator)


def train():
    (
        train_texts, train_intents, train_counts,
        eval_texts, eval_intents, eval_counts,
    ) = load_datasets()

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
    passed_count = sum(
        expected == predicted
        for expected, predicted in zip(eval_intents, predictions)
    )

    print("\nMODEL PERFORMANCE")
    accuracy_color = Fore.GREEN if accuracy >= EXPECTED_ACCURACY else Fore.RED
    print(
        f"Accuracy          : {accuracy_color}{accuracy:.2%}{Style.RESET_ALL} "
        f"({passed_count}/{len(eval_texts)} passed)"
    )
    print(f"Expected accuracy : {EXPECTED_ACCURACY:.0%}")

    print_results_table(eval_texts, eval_intents, predictions, probability_rows)

    print("\nCLASSIFICATION REPORT")
    labels = sorted(EXPECTED_INTENTS)
    print(classification_report(
        eval_intents, predictions, labels=labels, zero_division=0
    ))

    print("CONFUSION MATRIX")
    print(f"Labels: {labels}")
    print(confusion_matrix(eval_intents, predictions, labels=labels))

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    print(f"\nModel saved: {MODEL_PATH}")

    if accuracy < EXPECTED_ACCURACY:
        print(
            f"\n{Fore.RED}Accuracy is below the expected threshold. "
            "Review the fixed evaluation mistakes and improve the training data."
            f"{Style.RESET_ALL}"
        )
    else:
        print(
            f"\n{Fore.GREEN}Expected accuracy threshold achieved."
            f"{Style.RESET_ALL}"
        )


if __name__ == "__main__":
    train()
