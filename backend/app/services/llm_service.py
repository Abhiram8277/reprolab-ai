
import json
import logging
import time

import ollama

from backend.app.schemas.research import ResearchExtraction
from backend.app.services.section_service import identify_section


logger = logging.getLogger(__name__)


MODEL_NAME = "qwen2.5:1.5b"
MAX_CHUNK_CHARS = 900
MAX_CHUNKS = 3
MAX_OUTPUT_TOKENS = 2048
MAX_RETRIES = 1
NUM_CONTEXT = 4096

RELEVANT_SECTIONS = {
    "abstract",
    "introduction",
    "methodology",
    "experiments",
    "results",
    "discussion",
    "conclusion"
}

PRIORITY_SECTIONS = {
    "methodology": 5,
    "experiments": 5,
    "results": 4,
    "abstract": 3,
    "discussion": 2,
    "introduction": 1,
    "conclusion": 1
}

LIST_FIELDS = [
    "methods",
    "datasets",
    "hyperparameters",
    "evaluation_metrics",
    "reported_results"
]

EXPERIMENTAL_KEYWORDS = [
    "training",
    "optimizer",
    "learning rate",
    "batch size",
    "dropout",
    "warmup",
    "weight decay",
    "dataset",
    "evaluation",
    "hyperparameter",
    "steps",
    "epochs",
    "accuracy",
    "bleu",
    "f1-score",
    "precision",
    "recall"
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
                relevant_lines.append(
                    f"[SECTION: {current_section}] {line}"
                )

        if relevant_lines:
            selected.append({
                "page_number": page["page_number"],
                "text": "\n".join(relevant_lines)
            })

    if not detected_sections or not selected:
        selected = [
            {
                "page_number": page["page_number"],
                "text": page["text"]
            }
            for page in pages[:3]
            if page["text"].strip()
        ]

    logger.info(
        "Relevant text selected from %s pages",
        len(selected)
    )

    return selected


def create_chunks(pages):
    chunks = []

    for page in pages:
        text = page["text"]

        for start in range(0, len(text), MAX_CHUNK_CHARS):
            part = text[start:start + MAX_CHUNK_CHARS]

            if not part.strip():
                continue

            chunks.append({
                "page_number": page["page_number"],
                "text": part
            })

    return chunks


def get_chunk_priority(chunk):
    text = chunk["text"].lower()

    priority = 0

    for section, score in PRIORITY_SECTIONS.items():
        if f"[section: {section}]" in text:
            priority = max(priority, score)

    for keyword in EXPERIMENTAL_KEYWORDS:
        if keyword in text:
            priority += 1

    return priority


def select_chunks(chunks):
    if len(chunks) <= MAX_CHUNKS:
        return chunks

    ranked = sorted(
        enumerate(chunks),
        key=lambda item: (
            -get_chunk_priority(item[1]),
            item[0]
        )
    )

    selected_indexes = {
        index
        for index, chunk in ranked[:MAX_CHUNKS]
    }

    selected = [
        chunk
        for index, chunk in enumerate(chunks)
        if index in selected_indexes
    ]

    logger.info(
        "Selected %s chunks from %s total chunks",
        len(selected),
        len(chunks)
    )

    return selected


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
        objective.setdefault("page_number", default_page)
        objective.setdefault("evidence", "")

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
                item.setdefault("page_number", default_page)
                item.setdefault("evidence", "")

            else:
                continue

            normalized_items.append(item)

        normalized[field] = normalized_items

    return normalized


def build_prompt(page_text, retry=False):
    retry_instruction = ""

    if retry:
        retry_instruction = """
RETRY INSTRUCTIONS:
Return a smaller valid JSON response.
Include only the strongest findings.
Do not repeat information.
Do not invent missing values.
"""

    return f"""
You are an expert scientific research extraction system.

Extract information ONLY from the supplied research paper text.

Return one valid JSON object matching the supplied JSON schema.

EXTRACTION CATEGORIES:

1. Research objective:
Identify the main problem or research goal.

2. Methods:
Extract methods and algorithms actually proposed or used.
Do not extract unrelated prior work or future suggestions.

3. Datasets:
Extract datasets used in the authors' experiments.
Do not treat references or citations as experimental datasets.

4. Hyperparameters:
Extract explicitly reported experimental settings.
Look for optimizer, learning rate, batch size, training steps,
epochs, dropout, momentum, weight decay, random seed,
scheduler, warmup steps and other numerical settings.
Preserve exact reported values.

5. Evaluation metrics:
Extract metrics actually used to evaluate experiments.
Do not confuse hardware precision with evaluation metrics.

6. Reported results:
Extract numerical experimental results.
Preserve metric name, score, dataset and experimental context.

STRICT RULES:

- Never invent information.
- Use null for unavailable research objectives.
- Use empty lists for unavailable categories.
- Extract at most 1 finding per list category.
- Prioritize the most important experimental information.
- Keep values short and specific.
- Evidence must be a short exact quotation, preferably under 20 words.
- Never return lengthy explanations.
- Do not repeat the same finding in different categories.
- Every item must contain value, page_number and evidence.
- Evidence must be copied exactly from the supplied text.
- Use the actual page number from PAGE markers.
- Do not guess missing hyperparameters.
- Do not calculate missing results.
- Distinguish training steps from epochs.
- Distinguish token-based batches from example-based batches.
- Do not infer a fixed learning rate from a formula.
- Ignore references and bibliography information.
- Return valid JSON only.
- Do not include Markdown code fences.
- Do not explain your answer.

{retry_instruction}

RESEARCH TEXT:

{page_text}
"""


def call_model(page_text, json_schema, retry=False):
    prompt = build_prompt(page_text, retry)

    start_time = time.perf_counter()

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
            "num_ctx": NUM_CONTEXT,
            "num_predict": MAX_OUTPUT_TOKENS
        }
    )

    elapsed = time.perf_counter() - start_time

    raw_response = response["message"]["content"]

    logger.info(
        "Qwen response received | Time: %.2f seconds | Characters: %s",
        elapsed,
        len(raw_response)
    )

    logger.info(
    "LLM completion reason: %s | Prompt tokens: %s | Generated tokens: %s",
        response.get("done_reason", "unknown"),
        response.get("prompt_eval_count", "unknown"),
        response.get("eval_count", "unknown")
    )

    if not raw_response.strip():
        raise ValueError("Qwen returned an empty response")

    try:
        return json.loads(raw_response)

    except json.JSONDecodeError:
        logger.error(
            "Invalid JSON returned by Qwen. Response ending: %s",
            raw_response[-300:]
        )
        raise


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
    total_start_time = time.perf_counter()

    extraction = ResearchExtraction()

    relevant_pages = select_relevant_text(pages)

    all_chunks = create_chunks(relevant_pages)

    chunks = select_chunks(all_chunks)

    logger.info(
        "Research extraction started | Selected chunks: %s | Total chunks: %s",
        len(chunks),
        len(all_chunks)
    )

    if not chunks:
        logger.warning("No relevant research text found")
        return extraction

    json_schema = ResearchExtraction.model_json_schema()

    for index, chunk in enumerate(chunks, start=1):
        page_text = (
            f"[PAGE {chunk['page_number']}]\n"
            f"{chunk['text']}"
        )

        default_page = chunk["page_number"]

        result = None

        logger.info(
            "Starting chunk %s/%s | Page: %s | Characters: %s",
            index,
            len(chunks),
            default_page,
            len(page_text)
        )

        for attempt in range(MAX_RETRIES + 1):
            try:
                logger.info(
                    "Calling Qwen | Chunk: %s | Attempt: %s",
                    index,
                    attempt + 1
                )

                result = call_model(
                    page_text,
                    json_schema,
                    retry=(attempt > 0)
                )

                break

            except json.JSONDecodeError:
                logger.warning(
                    "Invalid JSON | Chunk: %s | Attempt: %s",
                    index,
                    attempt + 1
                )

                if attempt == MAX_RETRIES:
                    logger.error(
                        "All retries exhausted for chunk %s",
                        index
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
            "Chunk completed | %s/%s",
            index,
            len(chunks)
        )

    extraction = remove_duplicates(extraction)

    total_elapsed = time.perf_counter() - total_start_time

    logger.info(
        "Research extraction completed successfully | Total time: %.2f seconds",
        total_elapsed
    )

    return extraction
