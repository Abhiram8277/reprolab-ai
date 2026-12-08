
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


DATASET_PATTERNS = {
    "Fashion-MNIST": r"\bfashion[\s-]?mnist\b",
    "CIFAR-100": r"\bcifar[\s-]?100\b",
    "CIFAR-10": r"\bcifar[\s-]?10\b",
    "ImageNet": r"\bimagenet\b",
    "MNIST": r"\bmnist\b",
    "SQuAD": r"\bsquad(?:\s*v?\d+(?:\.\d+)?)?\b",
    "SuperGLUE": r"\bsuperglue\b",
    "GLUE": r"\bglue\b",
    "Penn Treebank": r"\bpenn[\s-]+treebank\b",
    "Wall Street Journal (WSJ)": r"\bwall street journal\b|\bwsj\b",
    "WikiText-103": r"\bwikitext[\s-]?103\b",
    "WikiText-2": r"\bwikitext[\s-]?2\b",
    "CoNLL-2003": r"\bconll[\s-]?2003\b",
    "SST-2": r"\bsst[\s-]?2\b",
    "IMDB": r"\bimdb\b",
    "MS COCO": r"\bms[\s-]?coco\b",
    "Cityscapes": r"\bcityscapes\b",
    "Pascal VOC": r"\bpascal\s*voc\b",
    "LibriSpeech": r"\blibrispeech\b"
}


MODEL_KEYWORDS = {
    "model",
    "method",
    "system",
    "approach",
    "parser"
}

DATASET_KEYWORDS = {
    "dataset",
    "data",
    "benchmark",
    "corpus"
}

SETTING_KEYWORDS = {
    "training",
    "setting",
    "regime",
    "supervision",
    "training setting",
    "experimental setting"
}


def identify_metric(header):

    if not header:
        return None

    header = str(header).lower()

    matches = [
        metric
        for metric, pattern in METRIC_PATTERNS.items()
        if re.search(pattern, header)
    ]

    if len(matches) != 1:
        return None

    return matches[0]


def identify_dataset(text):

    if not text:
        return None

    text = str(text)

    matches = []

    for dataset, pattern in DATASET_PATTERNS.items():

        if re.search(pattern, text, re.IGNORECASE):
            matches.append(dataset)

    if not matches:
        return None

    # Prefer the most specific matching dataset name.
    longest_match = max(matches, key=len)

    if matches.count(longest_match) > 1:
        return None

    return longest_match


def identify_model_column(headers):

    for index, header in enumerate(headers):

        header_text = str(header).lower()

        if any(
            re.search(
                r"\b" + re.escape(keyword) + r"\b",
                header_text
            )
            for keyword in MODEL_KEYWORDS
        ):
            return index

    return 0


def identify_dataset_column(headers):

    for index, header in enumerate(headers):

        header_text = str(header).lower()

        if any(
            re.search(
                r"\b" + re.escape(keyword) + r"\b",
                header_text
            )
            for keyword in DATASET_KEYWORDS
        ):
            return index

    return None


def identify_setting_column(headers):

    for index, header in enumerate(headers):

        header_text = str(header).lower().strip()

        if any(
            keyword in header_text
            for keyword in SETTING_KEYWORDS
        ):
            return index

    return None


def parse_number(value):

    if value is None:
        return None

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


def has_ambiguous_metric_context(header):

    header = str(header).upper()

    # A single score cannot safely be assigned to multiple
    # translation directions such as EN-DE and EN-FR.
    directions = re.findall(
        r"\bEN\s*[-–]\s*(?:DE|FR)\b",
        header
    )

    normalized_directions = {
        re.sub(r"\s+", "", direction)
        for direction in directions
    }

    return len(normalized_directions) > 1


def extract_model_score_pairs(
    table,
    metric,
    column_index,
    dataset_index=None,
    model_index=None,
    setting_index=None
):

    headers = table.get("headers", [])
    rows = table.get("rows", [])

    if model_index is None:
        model_index = identify_model_column(headers)

    candidates = []
    rejected_rows = []

    header_dataset = identify_dataset(headers[column_index])

    for row_index, row in enumerate(rows, start=1):

        if len(row) != len(headers):

            rejected_rows.append({
                "row_number": row_index,
                "reason": "Column count mismatch",
                "row": row
            })

            continue

        model_name = str(row[model_index]).strip()
        raw_score = str(row[column_index]).strip()

        score = parse_number(raw_score)

        if not model_name or score is None:

            rejected_rows.append({
                "row_number": row_index,
                "reason": "Ambiguous model or score",
                "row": row
            })

            continue

        dataset = header_dataset
        dataset_source = (
            "column_header"
            if header_dataset
            else None
        )

        if dataset_index is not None:

            row_dataset = str(row[dataset_index]).strip()

            if row_dataset:

                identified_dataset = identify_dataset(
                    row_dataset
                )

                dataset = identified_dataset or row_dataset
                dataset_source = "dataset_column"

        experimental_setting = None

        if setting_index is not None:

            setting_value = str(
                row[setting_index]
            ).strip()

            if setting_value:
                experimental_setting = setting_value

        evidence = " | ".join(
            f"{headers[index]}: {cell}"
            for index, cell in enumerate(row)
            if str(cell).strip()
        )

        candidates.append({
            "model": model_name,
            "metric": metric,
            "score": score,
            "raw_score": raw_score,
            "row_number": row_index,
            "dataset": dataset,
            "dataset_source": dataset_source,
            "experimental_setting": experimental_setting,
            "page_number": table.get("page_number"),
            "evidence": evidence,
            "evidence_source": "research_table"
        })

    return candidates, rejected_rows


def analyze_comparison_table(table):

    headers = table.get("headers", [])

    if len(headers) < 2:

        return {
            "status": "skipped",
            "reason": "Insufficient columns",
            "best_models": [],
            "comparisons": [],
            "rejected_rows": [],
            "page_number": table.get("page_number")
        }

    best_models = []
    comparisons = []
    rejected_rows = []

    model_index = identify_model_column(headers)
    dataset_index = identify_dataset_column(headers)
    setting_index = identify_setting_column(headers)

    for column_index, header in enumerate(headers):

        if column_index == model_index:
            continue

        if column_index == dataset_index:
            continue

        if column_index == setting_index:
            continue

        metric = identify_metric(header)

        if not metric:
            continue

        if has_ambiguous_metric_context(header):

            for row_index, row in enumerate(
                table.get("rows", []),
                start=1
            ):

                rejected_rows.append({
                    "row_number": row_index,
                    "reason": (
                        "Metric header contains multiple "
                        "evaluation directions; score attribution "
                        "is ambiguous"
                    ),
                    "metric": metric,
                    "header": str(header),
                    "row": row
                })

            continue

        direction = (
            "maximize"
            if metric in MAXIMIZE_METRICS
            else "minimize"
        )

        candidates, rejected = extract_model_score_pairs(
            table,
            metric,
            column_index,
            dataset_index,
            model_index,
            setting_index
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
            item
            for item in candidates
            if item["score"] == best_score
        ]

        winning_models = [
            item["model"]
            for item in winners
        ]

        best_dataset = winners[0]["dataset"]

        best_models.append({
            "model": winning_models[0],
            "score": best_score,
            "metric": metric,
            "direction": direction,
            "models": winning_models,
            "best_score": best_score,
            "dataset": best_dataset,
            "experimental_setting": winners[0][
                "experimental_setting"
            ],
            "comparison_count": len(candidates),
            "comparison_scope": (
                "parseable rows in extracted table"
            )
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
