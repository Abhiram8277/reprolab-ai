
import re


METRIC_PATTERNS = {
    "accuracy": r"\baccuracy\b",
    "precision": r"\bprecision\b",
    "recall": r"\brecall\b",
    "f1-score": r"\bf1(?:[\s-]?score)?\b",
    "bleu": r"\bbleu\b",
    "auc": r"\bauc\b",
    "rouge": r"\brouge(?:-?\d+)?\b",
    "rmse": r"\brmse\b",
    "mae": r"\bmae\b",
    "mse": r"\bmse\b",
    "loss": r"\bloss\b",
    "perplexity": r"\bperplexity\b",
    "ppl": r"\bppl\b"
}

MAXIMIZE_METRICS = {
    "accuracy", "precision", "recall",
    "f1-score", "bleu", "auc", "rouge"
}

MINIMIZE_METRICS = {
    "rmse", "mae", "mse",
    "loss", "perplexity", "ppl"
}


def identify_metric(header):

    header = str(header).lower()

    matches = [
        metric
        for metric, pattern in METRIC_PATTERNS.items()
        if re.search(pattern, header)
    ]

    if len(matches) != 1:
        return None

    return matches[0]


def parse_number(value):

    value = str(value).strip()

    if not re.fullmatch(
        r"-?\d+(?:\.\d+)?\s*%?",
        value
    ):
        return None

    try:
        return float(value.replace("%", "").strip())
    except ValueError:
        return None


def extract_model_score_pairs(table, metric, column_index):

    headers = table.get("headers", [])
    rows = table.get("rows", [])

    candidates = []
    rejected_rows = []

    for row_index, row in enumerate(rows, start=1):

        if len(row) != len(headers):

            rejected_rows.append({
                "row_number": row_index,
                "reason": "Column count mismatch"
            })
            continue

        model_name = str(row[0]).strip()
        raw_score = str(row[column_index]).strip()

        score = parse_number(raw_score)

        if not model_name or score is None:

            rejected_rows.append({
                "row_number": row_index,
                "reason": "Ambiguous model or score"
            })
            continue

        candidates.append({
            "model": model_name,
            "metric": metric,
            "score": score,
            "raw_score": raw_score,
            "row_number": row_index
        })

    return candidates, rejected_rows


def analyze_comparison_table(table):

    headers = table.get("headers", [])
    rows = table.get("rows", [])

    if len(headers) < 2:

        return {
            "status": "skipped",
            "reason": "Insufficient columns",
            "best_models": [],
            "comparisons": [],
            "page_number": table.get("page_number")
        }

    best_models = []
    comparisons = []
    rejected_rows = []

    for column_index, header in enumerate(headers):

        if column_index == 0:
            continue

        metric = identify_metric(header)

        if not metric:
            continue

        direction = (
            "maximize"
            if metric in MAXIMIZE_METRICS
            else "minimize"
        )

        candidates, rejected = extract_model_score_pairs(
            table,
            metric,
            column_index
        )

        rejected_rows.extend(rejected)

        if not candidates:
            continue

        comparisons.extend(candidates)

        best_score = (
            max(item["score"] for item in candidates)
            if direction == "maximize"
            else min(item["score"] for item in candidates)
        )

        winners = [
            item for item in candidates
            if item["score"] == best_score
        ]

        best_models.append({
            "metric": metric,
            "direction": direction,
            "best_score": best_score,
            "models": [
                item["model"] for item in winners
            ],
            "comparison_count": len(candidates),
            "comparison_scope": "parseable rows only"
        })

    return {
        "status": "analyzed" if best_models else "skipped",
        "page_number": table.get("page_number"),
        "comparisons": comparisons,
        "best_models": best_models,
        "rejected_rows": rejected_rows
    }


def analyze_research_tables(tables):

    return [
        analyze_comparison_table(table)
        for table in tables
    ]
