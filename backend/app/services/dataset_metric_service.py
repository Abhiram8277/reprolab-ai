
import re

DATASET_PATTERNS = [
    r"\b[A-Z][A-Za-z0-9-]*(?:\s+[A-Z][A-Za-z0-9-]*){0,5}\s+dataset\b",
    r"\bWMT\s*20\d{2}\b",
    r"\bPenn Treebank\b",
    r"\bImageNet\b",
    r"\bCIFAR[- ]?\d{1,2}\b",
    r"\bMNIST\b",
    r"\bSQuAD\b",
    r"\bGLUE\b",
    r"\bSuperGLUE\b"
]

METRIC_PATTERNS = {
    "BLEU": r"\bBLEU\b",
    "Accuracy": r"\baccuracy\b",
    "Precision": r"\bprecision\b",
    "Recall": r"\brecall\b",
    "F1-score": r"\bF1(?:[- ]?score)?\b",
    "ROUGE": r"\bROUGE(?:-\d+)?\b",
    "Perplexity": r"\bperplexity\b",
    "AUC": r"\bAUC\b",
    "WER": r"\bWER\b",
    "CER": r"\bCER\b"
}


def split_sentences(text):
    return re.split(r"(?<=[.!?])\s+", text)


def extract_datasets(pages):
    results = []
    seen = set()

    for page in pages:
        for sentence in split_sentences(page["text"]):
            for pattern in DATASET_PATTERNS:
                matches = re.findall(
                    pattern,
                    sentence,
                    re.IGNORECASE
                )

                for match in matches:
                    value = match.strip()
                    key = (value.lower(), page["page_number"])

                    if key not in seen:
                        results.append({
                            "value": value,
                            "page_number": page["page_number"],
                            "evidence": sentence.strip()
                        })
                        seen.add(key)

    return results


def extract_evaluation_metrics(pages):
    results = []
    seen = set()

    for page in pages:
        for sentence in split_sentences(page["text"]):
            for metric, pattern in METRIC_PATTERNS.items():
                if re.search(pattern, sentence, re.IGNORECASE):
                    key = (metric.lower(), page["page_number"])

                    if key not in seen:
                        results.append({
                            "value": metric,
                            "page_number": page["page_number"],
                            "evidence": sentence.strip()
                        })
                        seen.add(key)

    return results
