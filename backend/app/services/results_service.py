
import re

from backend.app.schemas.research import EvidenceItem


METRIC_PATTERNS = {
    "accuracy": r"\baccuracy\b",
    "precision": r"\bprecision\b",
    "recall": r"\brecall\b",
    "f1-score": r"\bf1[\s-]?score\b|\bf1\b",
    "auc": r"\b(?:roc[\s-]?)?auc\b",
    "bleu": r"\bbleu\b",
    "rouge": r"\brouge(?:-?\d+)?\b",
    "rmse": r"\brmse\b",
    "mae": r"\bmae\b",
    "mse": r"\bmse\b",
    "map": r"\bmap\b",
    "loss": r"\bloss\b"
}

NUMBER_PATTERN = re.compile(
    r"(?<![\w.])\d+(?:\.\d+)?\s*(?:%|percent)?",
    re.IGNORECASE
)


def split_sentences(text):

    return re.split(
        r"(?<=[.!?])\s+|\n+",
        text
    )


def extract_metric_results(pages):

    results = []
    seen = set()

    for page in pages:

        page_number = page["page_number"]
        text = page["text"]

        sentences = split_sentences(text)

        for sentence in sentences:

            sentence = sentence.strip()

            if not sentence:
                continue

            numbers = NUMBER_PATTERN.findall(sentence)

            if not numbers:
                continue

            for metric, pattern in METRIC_PATTERNS.items():

                if not re.search(
                    pattern,
                    sentence,
                    re.IGNORECASE
                ):
                    continue

                number = numbers[0].strip()

                value = f"{metric.upper()}: {number}"

                key = (
                    value.lower(),
                    page_number,
                    sentence.lower()
                )

                if key in seen:
                    continue

                seen.add(key)

                results.append(
                    EvidenceItem(
                        value=value,
                        page_number=page_number,
                        evidence=sentence
                    )
                )

    return results
