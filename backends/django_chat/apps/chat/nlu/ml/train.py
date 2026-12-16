"""Train and evaluate MedChat's shared multilingual conversation classifier."""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.feature_selection import SelectKBest, chi2
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.pipeline import FeatureUnion, Pipeline

BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "dataset" / "conversations"
MODEL_DIR = BASE_DIR / "models"
TRAIN_FILE = DATASET_DIR / "multilingual_train.json"
EVALUATION_FILE = DATASET_DIR / "multilingual_evaluation.json"
MODEL_PATH = MODEL_DIR / "conversation_classifier_multilingual.joblib"
RANDOM_STATE = 42
EXPECTED_ACCURACY = 0.90
EXPECTED_INTENTS = {
    "GREETING",
    "DATE_TIME",
    "FIND_AVAILABLE_DOCTORS",
    "AI_REQUIRED",
    "OUT_OF_CONTEXT",
}
SUPPORTED_LANGUAGES = {"en", "id", "mixed"}


def build_conversation_text(sample):
    """Serialize prior turns plus the current user turn in a stable format."""
    parts = []
    for turn in sample["context"][-6:]:
        role = str(turn["role"]).strip().upper()
        content = turn["content"].strip()
        if content:
            parts.append(f"{role}: {content}")
    parts.append(f"CURRENT_USER: {sample['message'].strip()}")
    return "\n".join(parts)


def read_dataset(path, name):
    if not path.exists():
        raise FileNotFoundError(f"{name} not found: {path}")
    samples = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(samples, list) or not samples:
        raise ValueError(f"{name} must be a non-empty JSON array.")

    texts, labels, ids, languages = [], [], [], []
    required = {"conversation_id", "language", "context", "message", "intent"}
    for index, sample in enumerate(samples, 1):
        if not isinstance(sample, dict) or required - set(sample):
            missing = required - set(sample) if isinstance(sample, dict) else required
            raise ValueError(f"{name}, item {index} missing fields: {sorted(missing)}")
        conversation_id = str(sample["conversation_id"]).strip()
        language = str(sample["language"]).strip().lower()
        message = sample["message"]
        context = sample["context"]
        intent = str(sample["intent"]).strip().upper()
        if not conversation_id or not isinstance(message, str) or not message.strip():
            raise ValueError(f"Invalid ID/message in {name}, item {index}.")
        if language not in SUPPORTED_LANGUAGES:
            raise ValueError(f"Unsupported language '{language}' in {name}, item {index}.")
        if not isinstance(context, list):
            raise ValueError(f"Context must be a list in {name}, item {index}.")
        for turn in context:
            if (not isinstance(turn, dict) or not isinstance(turn.get("role"), str)
                    or not isinstance(turn.get("content"), str)):
                raise ValueError(f"Invalid context turn in {name}, item {index}.")
        if intent not in EXPECTED_INTENTS:
            raise ValueError(f"Unexpected intent '{intent}' in {name}, item {index}.")
        ids.append(conversation_id)
        languages.append(language)
        texts.append(build_conversation_text(sample))
        labels.append(intent)

    if len(ids) != len(set(ids)):
        raise ValueError(f"Duplicate conversation_id found in {name}.")
    missing_intents = EXPECTED_INTENTS - set(labels)
    if missing_intents:
        raise ValueError(f"{name} is missing intents: {sorted(missing_intents)}")
    return texts, labels, ids, languages


def build_model():
    # Word features capture intent phrases; character features help with
    # spelling variation, loanwords, and Indonesian/English code-switching.
    features = FeatureUnion([
        ("word", TfidfVectorizer(
            lowercase=True, ngram_range=(1, 2), min_df=1,
            sublinear_tf=True, strip_accents="unicode",
        )),
        ("char", TfidfVectorizer(
            analyzer="char_wb", lowercase=True, ngram_range=(2, 5),
            min_df=1, sublinear_tf=True,
        )),
    ])
    return Pipeline([
        ("features", features),
        ("classifier", LogisticRegression(
            max_iter=2000, class_weight="balanced", random_state=RANDOM_STATE,
        )),
    ])


def main():
    parser = argparse.ArgumentParser(
        description="Train MedChat's shared English/Indonesian/mixed conversation NLU model."
    )
    parser.add_argument("--train-file", type=Path, default=TRAIN_FILE)
    parser.add_argument("--evaluation-file", type=Path, default=EVALUATION_FILE)
    parser.add_argument("--output", type=Path, default=MODEL_PATH)
    args = parser.parse_args()

    train_texts, train_labels, train_ids, train_languages = read_dataset(
        args.train_file, "Multilingual training dataset"
    )
    eval_texts, eval_labels, eval_ids, eval_languages = read_dataset(
        args.evaluation_file, "Multilingual evaluation dataset"
    )
    overlap = set(train_ids) & set(eval_ids)
    if overlap:
        raise ValueError(f"Training/evaluation ID leakage: {sorted(overlap)[:5]}")

    print(f"Training examples   : {len(train_texts)}")
    print(f"Evaluation examples : {len(eval_texts)}")
    print(f"Training languages  : {dict(Counter(train_languages))}")
    print(f"Evaluation languages: {dict(Counter(eval_languages))}")
    print(f"Training intents    : {dict(Counter(train_labels))}")

    model = build_model()
    model.fit(train_texts, train_labels)
    predictions = model.predict(eval_texts)
    accuracy = accuracy_score(eval_labels, predictions)
    print(f"\nOverall accuracy: {accuracy:.2%} ({sum(a == b for a, b in zip(eval_labels, predictions))}/{len(eval_labels)})")
    print("\nPer-language accuracy:")
    grouped = defaultdict(list)
    for language, actual, predicted in zip(eval_languages, eval_labels, predictions):
        grouped[language].append((actual, predicted))
    for language, rows in sorted(grouped.items()):
        score = sum(actual == predicted for actual, predicted in rows) / len(rows)
        print(f"  {language:<8} {score:.2%} ({sum(a == p for a, p in rows)}/{len(rows)})")
    print("\nClassification report:")
    print(classification_report(eval_labels, predictions, labels=sorted(EXPECTED_INTENTS), zero_division=0))
    print("Confusion matrix (sorted labels):")
    print(confusion_matrix(eval_labels, predictions, labels=sorted(EXPECTED_INTENTS)))

    args.output.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, args.output)
    print(f"\nModel saved: {args.output}")
    if accuracy < EXPECTED_ACCURACY:
        raise SystemExit(
            f"Accuracy {accuracy:.2%} is below the expected {EXPECTED_ACCURACY:.0%}; "
            "review evaluation errors before deployment."
        )


if __name__ == "__main__":
    main()
