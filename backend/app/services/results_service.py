
import re

from backend.app.schemas.research import EvidenceItem


METRIC_PATTERNS = {
    "accuracy": r"\baccuracy\b",
    "precision": r"\bprecision\b",
    "recall": r"\brecall\b",
    "f1-score": r"\bf1(?:[\s-]?score)?\b",
    "auc": r"\b(?:roc[\s-]?)?auc\b",
    "bleu": r"\bbleu(?:-\d+)?\b",
    "rouge": r"\brouge(?:-\d+)?\b",
    "rmse": r"\brmse\b",
    "mae": r"\bmae\b",
    "mse": r"\bmse\b",
    "map": r"\bmean average precision\b",
    "loss": r"\bloss\b"
}

NUMBER_PATTERN = re.compile(
    r"(?<![\w.])\d+(?:\.\d+)?\s*(?:%|percent)?",
    re.IGNORECASE
)

YEAR_PATTERN = re.compile(r"^(?:19|20)\d{2}$")

CITATION_PATTERN = re.compile(
    r"\[\s*\d+(?:\s*[-,]\s*\d+)*\s*\]"
)


def split_sentences(text):

    return re.split(
        r"(?<=[.!?])\s+|\n+",
        text
    )


def is_year(value):

    number = value.strip().replace("%", "").strip()

    return bool(YEAR_PATTERN.fullmatch(number))


def is_citation_number(sentence, start, end):

    for match in CITATION_PATTERN.finditer(sentence):

        if match.start() <= start and match.end() >= end:
            return True

    return False


def find_metric_value(sentence, metric_match):

    numbers = list(NUMBER_PATTERN.finditer(sentence))

    candidates = []

    for number_match in numbers:

        number = number_match.group().strip()

        if is_year(number):
            continue

        if is_citation_number(
            sentence,
            number_match.start(),
            number_match.end()
        ):
            continue

        distance = min(
            abs(number_match.start() - metric_match.end()),
            abs(metric_match.start() - number_match.end())
        )

        if distance > 50:
            continue

        between = sentence[
            min(number_match.end(), metric_match.end()):
            max(number_match.start(), metric_match.start())
        ].lower()

        context_before = sentence[
            max(0, number_match.start() - 35):
            number_match.start()
        ].lower()

        context_after = sentence[
            number_match.end():
            min(len(sentence), number_match.end() + 35)
        ].lower()

        score = 0

        if re.search(
            r"\b(score|value|of|is|was|achieved|reached|obtained|"
            r"reported|measured|equals?|at)\b",
            between
        ):
            score += 3

        if re.search(
            r"\b(score|achieve(?:s|d)?|reach(?:es|ed)?|"
            r"obtain(?:s|ed)?|report(?:s|ed)?|"
            r"measure(?:s|d)?|performance|result)\b",
            context_before
        ):
            score += 2

        if re.search(
            r"\b(score|respectively|on the test set)\b",
            context_after
        ):
            score += 1

        if "%" in number or "percent" in number.lower():
            score += 2

        candidates.append(
            (score, distance, number)
        )

    if not candidates:
        return None

    candidates.sort(
        key=lambda item: (-item[0], item[1])
    )

    best_score, _, best_number = candidates[0]

    if best_score < 2:
        return None

    return best_number


def extract_metric_results(pages):

    results = []
    seen = set()

    for page in pages:

        page_number = page["page_number"]

        for sentence in split_sentences(page["text"]):

            sentence = sentence.strip()

            if not sentence:
                continue

            for metric, pattern in METRIC_PATTERNS.items():

                for metric_match in re.finditer(
                    pattern,
                    sentence,
                    re.IGNORECASE
                ):

                    number = find_metric_value(
                        sentence,
                        metric_match
                    )

                    if number is None:
                        continue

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
