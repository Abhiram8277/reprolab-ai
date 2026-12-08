
import logging
import re
import fitz


logger = logging.getLogger(__name__)


CAPTION_PATTERN = re.compile(
    r"^\s*(?:Table|Tab\.?)\s*\d+[\s.:—-]*(.*)$",
    re.IGNORECASE
)

HEADER_KEYWORDS = {
    "model",
    "method",
    "system",
    "approach",
    "dataset",
    "data",
    "accuracy",
    "precision",
    "recall",
    "f1",
    "f1-score",
    "bleu",
    "rouge",
    "auc",
    "loss",
    "error",
    "performance",
    "metric"
}


def clean_cell(value):

    if value is None:
        return ""

    value = str(value)
    value = re.sub(r"\s+", " ", value)

    return value.strip()


def extract_table_caption(page_text, table_index):

    lines = page_text.splitlines()

    captions = []

    for line in lines:

        match = CAPTION_PATTERN.match(line.strip())

        if match:
            captions.append(line.strip())

    if table_index < len(captions):
        return captions[table_index]

    return f"Table {table_index + 1}"


def normalize_table(rows):

    normalized_rows = []

    for row in rows:

        if not row:
            continue

        cleaned_row = [
            clean_cell(cell)
            for cell in row
        ]

        if any(cleaned_row):
            normalized_rows.append(cleaned_row)

    if not normalized_rows:
        return []

    column_count = max(
        len(row) for row in normalized_rows
    )

    normalized_rows = [
        row + [""] * (column_count - len(row))
        for row in normalized_rows
    ]

    return normalized_rows


def identify_header_row(rows):

    if not rows:
        return 0

    best_index = 0
    best_score = -1

    for index, row in enumerate(rows[:3]):

        score = 0

        for cell in row:

            cell_text = cell.lower()

            if any(
                keyword in cell_text
                for keyword in HEADER_KEYWORDS
            ):
                score += 2

            if cell_text and not re.search(
                r"\d+(?:\.\d+)?%?",
                cell_text
            ):
                score += 1

        if score > best_score:
            best_score = score
            best_index = index

    return best_index


def extract_pdf_tables(pdf_bytes):

    document = fitz.open(
        stream=pdf_bytes,
        filetype="pdf"
    )

    extracted_tables = []

    try:

        for page_index, page in enumerate(
            document,
            start=1
        ):

            if not hasattr(page, "find_tables"):

                logger.warning(
                    "Table extraction is unavailable in this PyMuPDF version"
                )

                continue

            try:

                table_finder = page.find_tables()

                page_text = page.get_text("text")

                for table_index, table in enumerate(
                    table_finder.tables
                ):

                    raw_rows = table.extract()

                    rows = normalize_table(raw_rows)

                    if not rows:
                        continue

                    header_index = identify_header_row(rows)

                    headers = rows[header_index]

                    data_rows = rows[header_index + 1:]

                    extracted_tables.append({

                        "page_number": page_index,

                        "table_number": table_index + 1,

                        "caption": extract_table_caption(
                            page_text,
                            table_index
                        ),

                        "headers": headers,

                        "rows": data_rows,

                        "all_rows": rows,

                        "raw_rows": raw_rows,

                        "header_row_index": header_index,

                        "row_count": len(rows),

                        "data_row_count": len(data_rows),

                        "column_count": len(headers)

                    })

            except Exception:

                logger.exception(
                    "Table extraction failed on page %s",
                    page_index
                )

    finally:

        document.close()

    return extracted_tables
