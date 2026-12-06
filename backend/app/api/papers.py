
import asyncio
import logging
from backend.app.services.results_service import extract_metric_results
from fastapi import APIRouter, UploadFile, File, HTTPException

from backend.app.services.pdf_service import extract_pdf_text
from backend.app.services.section_service import extract_sections
from backend.app.services.llm_service import extract_research_information
from backend.app.services.evidence_service import validate_evidence
from backend.app.services.audit_service import audit_reproducibility

from backend.app.schemas.paper import (
    PaperExtractionResponse,
    ResearchAnalysisResponse
)

from backend.app.schemas.research import (
    ResearchExtraction,
    ResearchAnalysisResult,
    ReproducibilityAudit
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/papers",
    tags=["Research Papers"]
)

MAX_FILE_SIZE = 10 * 1024 * 1024


async def read_pdf_upload(file: UploadFile):

    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed"
        )

    content = await file.read(MAX_FILE_SIZE + 1)

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="PDF size must not exceed 10 MB"
        )

    if not content.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=400,
            detail="Invalid PDF file"
        )

    return content



async def get_verified_research(pages):

    extraction = await asyncio.to_thread(
        extract_research_information,
        pages
    )

    validated, rejected = validate_evidence(
        extraction,
        pages
    )

    verified_extraction = ResearchExtraction(
        research_objective=(
            validated["research_objective"][0]
            if validated["research_objective"]
            else None
        ),
        methods=validated["methods"],
        datasets=validated["datasets"],
        hyperparameters=validated["hyperparameters"],
        evaluation_metrics=validated["evaluation_metrics"],
        reported_results=validated["reported_results"]
    )

    # Extract numerical metric results using Python
    detected_results = await asyncio.to_thread(
        extract_metric_results,
        pages
    )

    # Merge LLM and Python results without exact duplicates
    existing_results = {
        (
            item.value.strip().lower(),
            item.page_number,
            item.evidence.strip().lower()
        )
        for item in verified_extraction.reported_results
    }

    for item in detected_results:

        key = (
            item.value.strip().lower(),
            item.page_number,
            item.evidence.strip().lower()
        )

        if key not in existing_results:

            verified_extraction.reported_results.append(item)
            existing_results.add(key)

    validated_count = sum(
        len(items)
        for items in validated.values()
    )

    validated_count += len(detected_results)

    rejected_count = sum(
        len(items)
        for items in rejected.values()
    )

    return (
        verified_extraction,
        validated_count,
        rejected_count
    )


@router.post(
    "/extract",
    response_model=PaperExtractionResponse
)
async def extract_paper(file: UploadFile = File(...)):

    try:

        content = await read_pdf_upload(file)

        extracted_data = await asyncio.to_thread(
            extract_pdf_text,
            content
        )

        return PaperExtractionResponse(
            filename=file.filename,
            total_pages=extracted_data["total_pages"],
            pages=extracted_data["pages"]
        )

    except HTTPException:
        raise

    except Exception as error:

        logger.exception("PDF extraction failed")

        raise HTTPException(
            status_code=400,
            detail="Unable to process this PDF document"
        ) from error

    finally:
        await file.close()


@router.post(
    "/analyze",
    response_model=ResearchAnalysisResponse
)
async def analyze_paper(file: UploadFile = File(...)):

    try:

        content = await read_pdf_upload(file)

        extracted_data = await asyncio.to_thread(
            extract_pdf_text,
            content
        )

        sections = extract_sections(
            extracted_data["pages"]
        )

        return ResearchAnalysisResponse(
            filename=file.filename,
            total_pages=extracted_data["total_pages"],
            detected_sections=len(sections),
            sections=sections
        )

    except HTTPException:
        raise

    except Exception as error:

        logger.exception("Research section analysis failed")

        raise HTTPException(
            status_code=400,
            detail="Unable to analyze this PDF document"
        ) from error

    finally:
        await file.close()


@router.post(
    "/extract-research",
    response_model=ResearchAnalysisResult
)
async def extract_research(file: UploadFile = File(...)):

    try:

        content = await read_pdf_upload(file)

        extracted_data = await asyncio.to_thread(
            extract_pdf_text,
            content
        )

        verified_extraction, validated_count, rejected_count = (
            await get_verified_research(extracted_data["pages"])
        )

        logger.info(
            "Research extraction completed: %s validated, %s rejected",
            validated_count,
            rejected_count
        )

        return ResearchAnalysisResult(
            filename=file.filename,
            extraction=verified_extraction,
            validated_claims=validated_count,
            rejected_claims=rejected_count
        )

    except HTTPException:
        raise

    except Exception as error:

        logger.exception("Research extraction failed")

        raise HTTPException(
            status_code=502,
            detail=(
                "Research extraction failed. "
                "Check the backend terminal for the detailed error."
            )
        ) from error

    finally:
        await file.close()


@router.post(
    "/audit",
    response_model=ReproducibilityAudit
)
async def audit_paper(file: UploadFile = File(...)):

    try:

        content = await read_pdf_upload(file)

        extracted_data = await asyncio.to_thread(
            extract_pdf_text,
            content
        )

        verified_extraction, validated_count, rejected_count = (
            await get_verified_research(extracted_data["pages"])
        )

        audit_result = audit_reproducibility(
            verified_extraction
        )

        logger.info(
            "Reproducibility audit completed for %s: score=%s, validated=%s, rejected=%s",
            file.filename,
            audit_result["reproducibility_score"],
            validated_count,
            rejected_count
        )

        return audit_result

    except HTTPException:
        raise

    except Exception as error:

        logger.exception("Reproducibility audit failed")

        raise HTTPException(
            status_code=502,
            detail=(
                "Reproducibility audit failed. "
                "Check the backend terminal for the detailed error."
            )
        ) from error

    finally:
        await file.close()
