
import re


METRIC_PATTERNS = {
    "accuracy": r"\baccuracy\b",
    "precision": r"\bprecision\b",
    "recall": r"\brecall\b",
    "f1-score": r"\bf1(?:[- ]score)?\b",
    "bleu": r"\bbleu\b",
    "auc": r"\bauc\b",
    "rouge": r"\brouge(?:-\w+)?\b",
    "rmse": r"\brmse\b",
    "mae": r"\bmae\b",
    "mse": r"\bmse\b",
    "loss": r"\bloss\b",
    "perplexity": r"\bperplexity\b",
    "ppl": r"\bppl\b"
}

MAXIMIZE_METRICS = {
    "accuracy",
    "precision",
    "recall",
    "f1-score",
    "bleu",
    "auc",
    "rouge"
}

MINIMIZE_METRICS = {
    "rmse",
    "mae",
    "mse",
    "loss",
    "perplexity",
    "ppl"
}

NUMBER_PATTERN = re.compile(
    r"^-?\d+(?:\.\d+)?%?$"
)


def identify_metric(header):

    if not header:
        return None

    header_text = str(header).lower()

    matches = [
        metric
        for metric, pattern in METRIC_PATTERNS.items()
        if re.search(pattern, header_text)
    ]

    if len(matches) != 1:
        return None

    metric = matches[0]

    if metric == "f1-score":
        return metric

    if metric in {"bleu", "rouge"}:
        return metric

    return metric


def parse_number(value):

    if value is None:
        return None

    value = str(value).strip()

    if not NUMBER_PATTERN.fullmatch(value):
        return None

    value = value.replace("%", "")

    try:
        return float(value)
    except ValueError:
        return None


def extract_model_score_pairs(table, metric_index):

    headers = table.get("headers", [])
    rows = table.get("rows", [])

    if not headers or metric_index >= len(headers):
        return [], []

    model_columns = [
        index
        for index, header in enumerate(headers)
        if re.search(r"\b(model|method|system|parser|approach)\b", str(header).lower())
    ]

    model_index = model_columns[0] if model_columns else 0

    comparisons = []
    rejected_rows = []

    for row in rows:

        if len(row) != len(headers):
            rejected_rows.append({
                "row": row,
                "reason": "Row column count does not match table headers"
            })
            continue

        model_name = str(row[model_index]).strip()
        score_value = row[metric_index]

        if not model_name:
            rejected_rows.append({
                "row": row,
                "reason": "Missing model name"
            })
            continue

        score = parse_number(score_value)

        if score is None:
            rejected_rows.append({
                "row": row,
                "reason": "Missing or ambiguous numerical score"
            })
            continue

        comparisons.append({
            "model": model_name,
            "score": score
        })

    return comparisons, rejected_rows


def analyze_comparison_table(table):

    headers = table.get("headers", [])

    if not headers:
        return {
            "status": "skipped",
            "reason": "No table headers found",
            "best_models": [],
            "comparisons": [],
            "rejected_rows": [],
            "skipped_metrics": []
        }

    best_models = []
    all_comparisons = []
    rejected_rows = []
    skipped_metrics = []

    for index, header in enumerate(headers):

        metric = identify_metric(header)

        if metric is None:
            continue

        comparisons, rejected = extract_model_score_pairs(
            table,
            index
        )

        rejected_rows.extend(rejected)

        if not comparisons:
            skipped_metrics.append(str(header))
            continue

        if metric in MAXIMIZE_METRICS:
            direction = "maximize"
            best_score = max(
                item["score"] for item in comparisons
            )

        elif metric in MINIMIZE_METRICS:
            direction = "minimize"
            best_score = min(
                item["score"] for item in comparisons
            )

        else:
            skipped_metrics.append(str(header))
            continue

        winning_models = [
            item["model"]
            for item in comparisons
            if item["score"] == best_score
        ]

        metric_comparison = {
            "metric": metric,
            "direction": direction,
            "best_score": best_score,
            "models": winning_models,
            "comparison_count": len(comparisons),
            "comparison_scope": "rows in extracted table"
        }

        all_comparisons.append(metric_comparison)

        best_models.append({
            "model": winning_models[0],
            "score": best_score,
            "metric": metric,
            "direction": direction,
            "models": winning_models,
            "best_score": best_score,
            "comparison_count": len(comparisons),
            "comparison_scope": "rows in extracted table"
        })

    if not best_models:
        return {
            "status": "skipped",
            "reason": "No reliable metric comparisons found",
            "best_models": [],
            "comparisons": all_comparisons,
            "page_number": table.get("page_number"),
            "skipped_metrics": skipped_metrics,
            "rejected_rows": rejected_rows
        }

    return {
        "status": "analyzed",
        "best_models": best_models,
        "comparisons": all_comparisons,
        "page_number": table.get("page_number"),
        "skipped_metrics": skipped_metrics,
        "rejected_rows": rejected_rows
    }


def analyze_research_tables(tables):

    results = []

    for table in tables:
        result = analyze_comparison_table(table)
        results.append(result)

    return results
