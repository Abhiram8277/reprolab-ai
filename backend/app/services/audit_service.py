
import re


REQUIRED_FIELDS = {
    "methods": "Method or algorithm",
    "datasets": "Dataset name",
    "hyperparameters": "Experimental hyperparameters",
    "evaluation_metrics": "Evaluation metrics",
    "reported_results": "Reported experimental results"
}


METRIC_KEYWORDS = {
    "accuracy",
    "precision",
    "recall",
    "f1",
    "f1-score",
    "bleu",
    "rouge",
    "perplexity",
    "auc",
    "wer",
    "cer",
    "mae",
    "mse",
    "rmse",
    "map"
}


HYPERPARAMETER_KEYWORDS = {
    "optimizer",
    "learning rate",
    "batch size",
    "batch",
    "epoch",
    "step",
    "dropout",
    "weight decay",
    "momentum",
    "warmup",
    "scheduler",
    "random seed",
    "beta",
    "epsilon",
    "label smoothing",
    "beam size",
    "length penalty"
}


METHOD_KEYWORDS = {
    "transformer",
    "cnn",
    "self-attention",
    "multi-head attention",
    "attention mechanism",
    "recurrent neural network",
    "convolutional neural network",
    "encoder-decoder",
    "neural network",
    "random forest",
    "decision tree",
    "support vector machine",
    "svm",
    "logistic regression",
    "linear regression",
    "k-means",
    "gradient descent",
    "algorithm",
    "architecture"
}


def get_item_value(item, field):
    if isinstance(item, dict):
        return item.get(field)

    return getattr(item, field, None)


def get_valid_items(items):
    valid_items = []

    for item in items:
        value = get_item_value(item, "value")
        evidence = get_item_value(item, "evidence")
        page_number = get_item_value(item, "page_number")

        if not value or not evidence or not page_number:
            continue

        if not str(value).strip() or not str(evidence).strip():
            continue

        try:
            if int(page_number) < 1:
                continue
        except (TypeError, ValueError):
            continue

        valid_items.append(item)

    return valid_items


def is_valid_method(item):
    value = str(get_item_value(item, "value")).lower()
    evidence = str(get_item_value(item, "evidence")).lower()

    combined = value + " " + evidence

    invalid_terms = [
        "nvidia",
        "gpu",
        "hardware",
        "warmup_steps",
        "warmup steps",
        "training steps",
        "batch size",
        "learning rate",
        "dropout",
        "floating-point capacity"
    ]

    if any(term in combined for term in invalid_terms):
        return False

    return any(
        keyword in value
        for keyword in METHOD_KEYWORDS
    )


def is_valid_dataset(item):
    value = str(get_item_value(item, "value")).lower()
    evidence = str(get_item_value(item, "evidence")).lower()

    reference_indicators = [
        "arxiv preprint",
        "proceedings of",
        "journal,",
        "vol.",
        "pages "
    ]

    if any(term in evidence for term in reference_indicators):
        return False

    usage_indicators = [
        "trained on",
        "training data",
        "dataset",
        "evaluated on",
        "used the",
        "used on",
        "portion of",
        "translation task",
        "test set",
        "development set"
    ]

    return (
        bool(value)
        and any(term in evidence for term in usage_indicators)
    )


def is_valid_hyperparameter(item):
    value = str(get_item_value(item, "value")).lower()
    evidence = str(get_item_value(item, "evidence")).lower()

    combined = value + " " + evidence

    return any(
        keyword in combined
        for keyword in HYPERPARAMETER_KEYWORDS
    )


def is_valid_metric(item):
    value = str(get_item_value(item, "value")).lower()
    evidence = str(get_item_value(item, "evidence")).lower()

    combined = value + " " + evidence

    if "single-precision" in combined:
        return False

    if "floating-point precision" in combined:
        return False

    return any(
        re.search(
            rf"\b{re.escape(metric)}\b",
            combined
        )
        for metric in METRIC_KEYWORDS
    )


def is_valid_result(item):
    value = str(get_item_value(item, "value")).lower()
    evidence = str(get_item_value(item, "evidence")).lower()

    combined = value + " " + evidence

    if any(term in combined for term in [
        "warmup_steps",
        "warmup steps",
        "section ",
        "single-precision",
        "floating-point capacity"
    ]):
        return False

    has_number = bool(
        re.search(r"\d+(?:\.\d+)?", value)
    )

    has_metric = any(
        re.search(
            rf"\b{re.escape(metric)}\b",
            combined
        )
        for metric in METRIC_KEYWORDS
    )

    return has_number and has_metric


def audit_reproducibility(extraction):
    findings = []
    available = []
    missing = []

    validators = {
        "methods": is_valid_method,
        "datasets": is_valid_dataset,
        "hyperparameters": is_valid_hyperparameter,
        "evaluation_metrics": is_valid_metric,
        "reported_results": is_valid_result
    }

    completed_checks = 0

    for field, description in REQUIRED_FIELDS.items():
        items = getattr(extraction, field, [])

        valid_items = get_valid_items(items)

        validator = validators[field]

        meaningful_items = [
            item
            for item in valid_items
            if validator(item)
        ]

        if meaningful_items:
            available.append(description)
            completed_checks += 1

        else:
            missing.append(description)

            findings.append({
                "field": field,
                "issue": (
                    f"{description} is missing or lacks "
                    "sufficient evidence"
                ),
                "severity": (
                    "high"
                    if field in ["methods", "datasets"]
                    else "medium"
                )
            })

    total_checks = len(REQUIRED_FIELDS)

    score = round(
        (completed_checks / total_checks) * 100
    )

    findings.append({
        "field": "overall",
        "issue": (
            "This score measures evidence-backed extraction "
            "coverage. It is not proof that an experiment "
            "can be independently reproduced."
        ),
        "severity": "low"
    })

    return {
        "reproducibility_score": score,
        "available_details": available,
        "missing_details": missing,
        "findings": findings,
        "total_checks": total_checks,
        "completed_checks": completed_checks
    }
