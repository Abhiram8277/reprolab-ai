
import logging
import re
import fitz


logger = logging.getLogger(__name__)


def clean_cell(value):

    if value is None:
        return ""

    value = str(value)
    value = re.sub(r"\s+", " ", value)

    return value.strip()


def extract_table_caption(page_text, table_index):

    lines = page_text.splitlines()

    caption_pattern = re.compile(
        r"^\s*(?:Table|Tab\.?)\s*\d+[\s.:—-]*(.*)$",
        re.IGNORECASE
    )

    captions = []

    for line in lines:

        match = caption_pattern.match(line.strip())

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

    return normalized_rows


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

                for table_index, table in enumerate(
                    table_finder.tables
                ):

                    rows = normalize_table(
                        table.extract()
                    )

                    if not rows:
                        continue

                    extracted_tables.append({
                        "page_number": page_index,
                        "table_number": table_index + 1,
                        "caption": extract_table_caption(
                            page.get_text("text"),
                            table_index
                        ),
                        "headers": rows[0],
                        "rows": rows[1:],
                        "all_rows": rows,
                        "row_count": len(rows),
                        "column_count": max(
                            len(row) for row in rows
                        )
                    })

            except Exception:

                logger.exception(
                    "Table extraction failed on page %s",
                    page_index
                )

    finally:

        document.close()

    return extracted_tables
