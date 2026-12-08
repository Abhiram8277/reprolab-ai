
import re

from backend.app.schemas.research import (
    ResearchExtraction,
    EvidenceItem
)


CONFIGURATION_KEYWORDS = {
    "optimizer": [
        r"\badamw?\b",
        r"\bsgd\b",
        r"\brmsprop\b",
        r"\badagrad\b",
        r"\boptimizer\b"
    ],
    "learning_rate": [
        r"\blearning rate\b",
        r"\blr\s*=",
        r"\blearning-rate\b"
    ],
    "batch_size": [
        r"\bbatch size\b",
        r"\bmini[- ]batch\b",
        r"\bsource tokens\b",
        r"\btarget tokens\b"
    ],
    "training_steps": [
        r"\btraining steps?\b",
        r"\bsteps?\b"
    ],
    "epochs": [
        r"\bepochs?\b"
    ],
    "weight_decay": [
        r"\bweight decay\b"
    ],
    "dropout": [
        r"\bdropout\b",
    ],
    "label_smoothing": [
        r"\blabel smoothing\b"
    ],
    "momentum": [
        r"\bmomentum\b"
    ],
    "random_seed": [
        r"\brandom seed\b",
        r"\brandom state\b"
    ],
    "scheduler": [
        r"\bscheduler\b",
        r"\blearning rate schedule\b",
        r"\bwarmup_steps\b",
        r"\bwarmup steps\b",
        r"\binverse square root\b"
    ],
    "beam_size": [
        r"\bbeam size\b"
    ],
    "length_penalty": [
        r"\blength penalty\b"
    ]
}


REQUIRED_PARAMETERS = [
    "optimizer",
    "learning_rate",
    "batch_size",
    "training_steps"
]


def normalize_text(value):
    return re.sub(r"\s+", " ", value).strip()


def normalize_key(value):
    return normalize_text(value).casefold()


def categorize_hyperparameter(value, evidence=""):

    text = f"{value} {evidence}".lower()

    for category, patterns in CONFIGURATION_KEYWORDS.items():

        for pattern in patterns:

            if re.search(pattern, text):
                return category

    return "other"


def add_unique(items, seen, value):

    cleaned_value = normalize_text(value)
    key = normalize_key(cleaned_value)

    if cleaned_value and key not in seen:
        items.append(cleaned_value)
        seen.add(key)


def extract_explicit_hyperparameters(pages):

    extracted = []

    patterns = [
        (
            "optimizer",
            r"We used the Adam optimizer.{0,180}\."
        ),
        (
            "warmup",
            r"warmup_steps\s*=\s*[\d,]+"
        ),
        (
            "batch",
            r"Each training batch contained.{0,180}\."
        ),
        (
            "training",
            r"We trained the base models for.{0,100}\."
        ),
        (
            "training",
            r"The big models were trained for.{0,100}\."
        ),
        (
            "dropout",
            r"For the base model, we use a rate of\s*Pdrop\s*=\s*[\d.]+"
        ),
        (
            "label_smoothing",
            r"label smoothing of value\s*[^.\n]+"
        ),
        (
            "scheduler",
            r"We varied the learning rate over the course of training.{0,220}\."
        )
    ]

    seen = set()

    for page in pages:

        page_text = normalize_text(page["text"])

        for category, pattern in patterns:

            matches = re.finditer(
                pattern,
                page_text,
                re.IGNORECASE
            )

            for match in matches:

                evidence = match.group(0).strip()

                key = (
                    category,
                    page["page_number"],
                    normalize_key(evidence)
                )

                if key in seen:
                    continue

                seen.add(key)

                extracted.append(
                    EvidenceItem(
                        value=evidence,
                        page_number=page["page_number"],
                        evidence=evidence
                    )
                )

    return extracted


def build_experiment_config(
    extraction: ResearchExtraction,
    pages=None
):

    config = {
        "model": None,
        "method": [],
        "dataset": [],
        "hyperparameters": {},
        "evaluation_metrics": [],
        "reported_results": [],
        "missing_parameters": [],
        "evidence": []
    }

    method_seen = set()
    dataset_seen = set()
    metric_seen = set()
    result_seen = set()
    evidence_seen = set()

    for method in extraction.methods:

        add_unique(
            config["method"],
            method_seen,
            method.value
        )

        evidence_key = (
            "method",
            normalize_key(method.value),
            method.page_number
        )

        if evidence_key not in evidence_seen:

            config["evidence"].append({
                "field": "method",
                "value": method.value,
                "page_number": method.page_number,
                "evidence": method.evidence
            })

            evidence_seen.add(evidence_key)

    for dataset in extraction.datasets:

        add_unique(
            config["dataset"],
            dataset_seen,
            dataset.value
        )

        evidence_key = (
            "dataset",
            normalize_key(dataset.value),
            dataset.page_number
        )

        if evidence_key not in evidence_seen:

            config["evidence"].append({
                "field": "dataset",
                "value": dataset.value,
                "page_number": dataset.page_number,
                "evidence": dataset.evidence
            })

            evidence_seen.add(evidence_key)

    hyperparameter_items = list(
        extraction.hyperparameters
    )

    if pages:

        hyperparameter_items.extend(
            extract_explicit_hyperparameters(pages)
        )

    for item in hyperparameter_items:

        category = categorize_hyperparameter(
            item.value,
            item.evidence
        )

        config["hyperparameters"].setdefault(
            category,
            []
        )

        hyperparameter = {
            "value": item.value,
            "page_number": item.page_number,
            "evidence": item.evidence
        }

        duplicate = any(
            normalize_key(existing["value"]) == normalize_key(item.value)
            and existing["page_number"] == item.page_number
            for existing in config["hyperparameters"][category]
        )

        if not duplicate:

            config["hyperparameters"][category].append(
                hyperparameter
            )

            config["evidence"].append({
                "field": f"hyperparameters.{category}",
                **hyperparameter
            })

    for metric in extraction.evaluation_metrics:

        key = normalize_key(metric.value)

        if key not in metric_seen:

            config["evaluation_metrics"].append({
                "value": metric.value,
                "page_number": metric.page_number,
                "evidence": metric.evidence
            })

            metric_seen.add(key)

    for result in extraction.reported_results:

        key = normalize_key(result.value)

        if key not in result_seen:

            config["reported_results"].append({
                "value": result.value,
                "page_number": result.page_number,
                "evidence": result.evidence
            })

            result_seen.add(key)

    for parameter in REQUIRED_PARAMETERS:

        if parameter not in config["hyperparameters"]:
            config["missing_parameters"].append(parameter)

    return config
