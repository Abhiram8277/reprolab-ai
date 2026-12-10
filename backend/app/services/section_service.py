
import re


SECTION_PATTERNS = {
    "abstract": r"^abstract$",
    "introduction": r"^(?:\d+(?:\.\d+)*\.?\s*)?introduction$",
    "related_work": r"^(?:\d+(?:\.\d+)*\.?\s*)?(?:related work|literature review|previous work)$",
    "background": r"^(?:\d+(?:\.\d+)*\.?\s*)?background$",
    "methodology": r"^(?:\d+(?:\.\d+)*\.?\s*)?(?:methodology|method|proposed method|approach|model architecture|model|encoder and decoder stacks|attention|scaled dot-product attention|multi-head attention|applications of attention in our model|position-wise feed-forward networks|embeddings and softmax|positional encoding)$",
    "experiments": r"^(?:\d+(?:\.\d+)*\.?\s*)?(?:experiments|experimental setup|experimental evaluation|training|training data and batching|hardware and schedule|optimizer|regularization|regularisation|implementation details)$",
    "results": r"^(?:\d+(?:\.\d+)*\.?\s*)?(?:results|experimental results|evaluation|machine translation|model variations|english constituency parsing)$",
    "discussion": r"^(?:\d+(?:\.\d+)*\.?\s*)?discussion$",
    "conclusion": r"^(?:\d+(?:\.\d+)*\.?\s*)?(?:conclusion|conclusions|conclusion and future work)$",
    "references": r"^(?:\d+(?:\.\d+)*\.?\s*)?(?:references|bibliography)$"
}


def normalize_text(text: str):
    text = str(text).replace("\x00", "")
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


def identify_section(line: str):
    normalized = normalize_text(line).lower()
    normalized = normalized.strip(" .:")

    for section_name, pattern in SECTION_PATTERNS.items():
        if re.fullmatch(pattern, normalized, re.IGNORECASE):
            return section_name

    return None


def build_table_header_lookup(tables):
    lookup = {}

    for table in tables or []:
        page_number = table.get("page_number")

        if page_number is None:
            continue

        headers = table.get("headers", [])

        for header in headers:
            normalized = normalize_text(header).lower()

            if normalized:
                lookup.setdefault(page_number, set()).add(normalized)

    return lookup


def is_table_header(line, page_number, header_lookup):
    normalized = normalize_text(line).lower()

    return normalized in header_lookup.get(page_number, set())


def extract_sections(pages, tables=None):
    sections = []
    current_section = None

    header_lookup = build_table_header_lookup(tables)

    for page in pages:
        page_number = page["page_number"]

        for line in page["text"].splitlines():
            section_name = identify_section(line)

            if section_name and is_table_header(
                line,
                page_number,
                header_lookup
            ):
                section_name = None

            if section_name:
                current_section = {
                    "section_name": section_name,
                    "start_page": page_number,
                    "text": ""
                }

                sections.append(current_section)

            elif current_section:
                current_section["text"] += line.strip() + "\n"

    for section in sections:
        section["text"] = normalize_text(section["text"])

    return sections
