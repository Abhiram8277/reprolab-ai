
import json
import logging
import ollama

from backend.app.schemas.research import ResearchExtraction
from backend.app.services.section_service import identify_section


logger = logging.getLogger(__name__)

MODEL_NAME = "qwen2.5:1.5b"

MAX_CHUNK_CHARS = 2000
MAX_CHUNKS = 4
MAX_OUTPUT_TOKENS = 768

RELEVANT_SECTIONS = {
    "abstract",
    "introduction",
    "methodology",
    "experiments",
    "results",
    "discussion",
    "conclusion"
}

LIST_FIELDS = [
    "methods",
    "datasets",
    "hyperparameters",
    "evaluation_metrics",
    "reported_results"
]


def select_relevant_text(pages):

    selected = []
    current_section = None
    detected_sections = False

    for page in pages:

        relevant_lines = []

        for line in page["text"].splitlines():

            section = identify_section(line)

            if section:
                current_section = section
                detected_sections = True

            if current_section in RELEVANT_SECTIONS:
                relevant_lines.append(line)

        if relevant_lines:

            selected.append({
                "page_number": page["page_number"],
                "text": "\n".join(relevant_lines)
            })

    if not detected_sections or not selected:

        selected = [
            page for page in pages[:3]
            if page["text"].strip()
        ]

    return selected


def create_chunks(pages):

    chunks = []
    current_chunk = []
    current_size = 0

    for page in pages:

        text = page["text"]

        for start in range(0, len(text), MAX_CHUNK_CHARS):

            part = text[start:start + MAX_CHUNK_CHARS]

            if current_size + len(part) > MAX_CHUNK_CHARS:

                if current_chunk:
                    chunks.append(current_chunk)

                current_chunk = []
                current_size = 0

            current_chunk.append({
                "page_number": page["page_number"],
                "text": part
            })

            current_size += len(part)

    if current_chunk:
        chunks.append(current_chunk)

    return chunks


def select_chunks(chunks):

    if len(chunks) <= MAX_CHUNKS:
        return chunks

    indexes = [
        round(
            i * (len(chunks) - 1) / (MAX_CHUNKS - 1)
        )
        for i in range(MAX_CHUNKS)
    ]

    return [
        chunks[index]
        for index in indexes
    ]


def normalize_extraction(data, default_page):

    normalized = {}

    objective = data.get("research_objective")

    if isinstance(objective, str):

        objective = {
            "value": objective,
            "page_number": default_page,
            "evidence": ""
        }

    elif isinstance(objective, dict):

        objective.setdefault(
            "page_number",
            default_page
        )

        objective.setdefault(
            "evidence",
            ""
        )

    else:
        objective = None

    normalized["research_objective"] = objective

    for field in LIST_FIELDS:

        items = data.get(field)

        if items is None:
            items = []

        if isinstance(items, dict):
            items = [items]

        if not isinstance(items, list):
            items = []

        normalized_items = []

        for item in items:

            if isinstance(item, str):

                item = {
                    "value": item,
                    "page_number": default_page,
                    "evidence": ""
                }

            elif isinstance(item, dict):

                item.setdefault(
                    "page_number",
                    default_page
                )

                item.setdefault(
                    "evidence",
                    ""
                )

            else:
                continue

            normalized_items.append(item)

        normalized[field] = normalized_items

    return normalized


def build_prompt(page_text, retry=False):

    retry_instruction = ""

    if retry:

        retry_instruction = """
This is a retry because your previous JSON was incomplete.

Make the response extremely short.
Include only the strongest supported information.
Keep evidence quotations below 8 words.
Do not repeat information.
"""

    return f"""
You are a scientific research information extraction system.

Extract research information ONLY from the supplied paper text.

Return one JSON object matching the supplied JSON schema.

Extract these categories:

1. Research objective.
2. Methods and algorithms.
3. Datasets.
4. Hyperparameters.
5. Evaluation metrics.
6. Reported results.

STRICT RULES:

- Never invent information.
- Research objective must be null if unavailable.
- Use empty lists for unavailable categories.
- Extract at most ONE item per list category.
- Every item must have value, page_number and evidence.
- Evidence must be copied exactly from the supplied text.
- Keep evidence below 8 words whenever possible.
- Use the actual page number from PAGE markers.
- Do not confuse related work with the authors' contribution.
- Do not guess missing hyperparameters.
- Do not calculate missing results.
- Avoid duplicate information.
- Return valid JSON only.
- Do not include Markdown code fences.
- Do not explain your answer.

{retry_instruction}

RESEARCH TEXT:

{page_text}
"""


def call_model(page_text, json_schema, retry=False):

    prompt = build_prompt(
        page_text,
        retry
    )

    response = ollama.chat(
        model=MODEL_NAME,
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        format=json_schema,
        options={
            "temperature": 0,
            "num_ctx": 2048,
            "num_predict": MAX_OUTPUT_TOKENS
        }
    )

    raw_response = response["message"]["content"]

    logger.info(
        "LLM response length: %s characters",
        len(raw_response)
    )

    if not raw_response.strip():

        raise ValueError(
            "Qwen returned an empty response"
        )

    logger.info(
        "LLM response ending: %s",
        raw_response[-150:]
    )

    return json.loads(raw_response)


def remove_duplicates(extraction):

    for field in LIST_FIELDS:

        unique_items = []
        seen = set()

        for item in getattr(extraction, field):

            key = (
                item.value.strip().lower(),
                item.page_number,
                item.evidence.strip().lower()
            )

            if key not in seen:

                seen.add(key)
                unique_items.append(item)

        setattr(
            extraction,
            field,
            unique_items
        )

    return extraction


def extract_research_information(pages):

    extraction = ResearchExtraction()

    relevant_pages = select_relevant_text(pages)

    all_chunks = create_chunks(relevant_pages)

    chunks = select_chunks(all_chunks)

    logger.info(
        "Research extraction started: %s selected chunks from %s total chunks",
        len(chunks),
        len(all_chunks)
    )

    if not chunks:

        logger.warning(
            "No relevant research text found"
        )

        return extraction

    json_schema = ResearchExtraction.model_json_schema()

    for index, chunk in enumerate(chunks, start=1):

        page_text = "\n\n".join(
            f"[PAGE {page['page_number']}]\n{page['text']}"
            for page in chunk
        )

        default_page = chunk[0]["page_number"]

        result = None

        for attempt in range(2):

            try:

                result = call_model(
                    page_text,
                    json_schema,
                    retry=(attempt == 1)
                )

                break

            except json.JSONDecodeError:

                logger.warning(
                    "Incomplete JSON in chunk %s, attempt %s",
                    index,
                    attempt + 1
                )

                if attempt == 1:
                    logger.exception(
                        "JSON generation failed after retry"
                    )
                    raise

            except Exception:

                logger.exception(
                    "LLM inference failed in chunk %s",
                    index
                )

                raise

        if not isinstance(result, dict):

            raise ValueError(
                f"Invalid JSON object in chunk {index}"
            )

        normalized = normalize_extraction(
            result,
            default_page
        )

        page_extraction = ResearchExtraction.model_validate(
            normalized
        )

        if (
            page_extraction.research_objective
            and not extraction.research_objective
        ):

            extraction.research_objective = (
                page_extraction.research_objective
            )

        for field in LIST_FIELDS:

            getattr(extraction, field).extend(
                getattr(page_extraction, field)
            )

        logger.info(
            "Research extraction completed: chunk %s/%s",
            index,
            len(chunks)
        )

    extraction = remove_duplicates(extraction)

    logger.info(
        "Research extraction completed successfully"
    )

    return extraction
