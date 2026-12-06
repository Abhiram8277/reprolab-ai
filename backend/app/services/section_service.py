
import re


SECTION_PATTERNS = {
    "abstract": r"^abstract$",
    "introduction": r"^(?:\d+\.?\s*)?introduction$",
    "related_work": r"^(?:\d+\.?\s*)?(?:related work|literature review|previous work)$",
    "background": r"^(?:\d+\.?\s*)?background$",
    "methodology": r"^(?:\d+\.?\s*)?(?:methodology|method|proposed method|approach|model architecture)$",
    "experiments": r"^(?:\d+\.?\s*)?(?:experiments|experimental setup|experimental evaluation)$",
    "results": r"^(?:\d+\.?\s*)?(?:results|experimental results|evaluation)$",
    "discussion": r"^(?:\d+\.?\s*)?discussion$",
    "conclusion": r"^(?:\d+\.?\s*)?(?:conclusion|conclusions|conclusion and future work)$",
    "references": r"^(?:\d+\.?\s*)?(?:references|bibliography)$"
}


def normalize_text(text: str):
    text = text.replace("\x00", "")
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


def identify_section(line: str):

    normalized = normalize_text(line).lower()

    normalized = normalized.strip(" .:")

    for section_name, pattern in SECTION_PATTERNS.items():

        if re.fullmatch(pattern, normalized, re.IGNORECASE):
            return section_name

    return None


def extract_sections(pages):

    sections = []
    current_section = None

    for page in pages:

        page_number = page["page_number"]

        lines = page["text"].splitlines()

        for line in lines:

            section_name = identify_section(line)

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
