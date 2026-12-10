import asyncio
import logging
from backend.app.services.experiment_config_service import build_experiment_config
from backend.app.services.dataset_metric_service import (
    extract_datasets,
    extract_evaluation_metrics
)
from backend.app.services.results_service import extract_metric_results
from fastapi import APIRouter, UploadFile, File, HTTPException
from backend.app.services.table_service import extract_pdf_tables
from backend.app.services.pdf_service import extract_pdf_text
from backend.app.services.section_service import extract_sections
from backend.app.services.llm_service import extract_research_information
from backend.app.services.evidence_service import validate_evidence
from backend.app.services.audit_service import audit_reproducibility
from backend.app.services.table_analysis_service import analyze_research_tables
from backend.app.schemas.paper import (
    PaperExtractionResponse,
    ResearchAnalysisResponse
)

from backend.app.schemas.research import (
    EvidenceItem,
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





async def get_verified_research(pages, tables=None):

    extraction = await asyncio.to_thread(
        extract_research_information,
        pages,
        tables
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

    detected_results = await asyncio.to_thread(
        extract_metric_results,
        pages
    )

    detected_datasets = await asyncio.to_thread(
        extract_datasets,
        pages
    )

    detected_metrics = await asyncio.to_thread(
        extract_evaluation_metrics,
        pages
    )

    def get_value(item, field):

        if isinstance(item, dict):
            return item.get(field)

        return getattr(item, field, None)

    def merge_items(existing, new_items):

        existing_keys = {
            (
                item.value.strip().lower(),
                item.page_number,
                item.evidence.strip().lower()
            )
            for item in existing
        }

        added = 0

        for item in new_items:

            value = get_value(item, "value")
            page_number = get_value(item, "page_number")
            evidence = get_value(item, "evidence")

            if not value or not page_number or not evidence:
                continue

            value = str(value).strip()
            evidence = str(evidence).strip()

            key = (
                value.lower(),
                page_number,
                evidence.lower()
            )

            if key not in existing_keys:

                existing.append(
                    EvidenceItem(
                        value=value,
                        page_number=page_number,
                        evidence=evidence
                    )
                )

                existing_keys.add(key)
                added += 1

        return added

    results_added = merge_items(
        verified_extraction.reported_results,
        detected_results
    )

    datasets_added = merge_items(
        verified_extraction.datasets,
        detected_datasets
    )

    metrics_added = merge_items(
        verified_extraction.evaluation_metrics,
        detected_metrics
    )

    validated_count = sum(
        len(items)
        for items in validated.values()
    )

    validated_count += (
        results_added
        + datasets_added
        + metrics_added
    )

    rejected_count = sum(
        len(items)
        for items in rejected.values()
    )

    return (
        verified_extraction,
        validated_count,
        rejected_count
    )


def build_experimental_results(tables, table_analysis):

    experimental_results = []
    
    for table, analysis in zip(tables, table_analysis):

        if analysis.get("status") != "analyzed":
            continue

        for comparison in analysis.get("comparisons", []):

            experimental_results.append({

                "model": comparison.get("model"),

                "dataset": comparison.get("dataset"),

                "metric": comparison.get("metric"),

                "score": comparison.get("score"),
                "experimental_setting": comparison.get(
                        "experimental_setting"
                ),

                "page_number": comparison.get(
                    "page_number",
                    table.get("page_number")
                ),

                "evidence": comparison.get("evidence"),

                "evidence_source": comparison.get(
                    "evidence_source",
                    "research_table"
                ),

                "dataset_source": comparison.get(
                    "dataset_source"
                ),

                "table_number": table.get("table_number"),

                "table_caption": table.get("caption")

            })

    return experimental_results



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

@router.post("/extract-tables")
async def extract_tables(file: UploadFile = File(...)):

    try:

        content = await read_pdf_upload(file)

        tables = await asyncio.to_thread(
            extract_pdf_tables,
            content
        )

        logger.info(
            "Table extraction completed: %s tables found",
            len(tables)
        )

        return {
            "filename": file.filename,
            "total_tables": len(tables),
            "tables": tables
        }

    except HTTPException:
        raise

    except Exception as error:

        logger.exception("PDF table extraction failed")

        raise HTTPException(
            status_code=500,
            detail="Unable to extract tables from this PDF"
        ) from error

    finally:
        await file.close()


@router.post("/analyze-tables")
async def analyze_tables(file: UploadFile = File(...)):

    try:

        content = await read_pdf_upload(file)

        tables = await asyncio.to_thread(
            extract_pdf_tables,
            content
        )

        analysis = await asyncio.to_thread(
            analyze_research_tables,
            tables
        )

        analyzed_count = sum(
            1 for item in analysis
            if item["status"] == "analyzed"
        )

        logger.info(
            "Table analysis completed: %s tables extracted, %s analyzed",
            len(tables),
            analyzed_count
        )

        return {
            "filename": file.filename,
            "total_tables": len(tables),
            "analyzed_tables": analyzed_count,
            "tables": tables,
            "analysis": analysis
        }

    except HTTPException:
        raise

    except Exception as error:

        logger.exception("Research table analysis failed")

        raise HTTPException(
            status_code=500,
            detail="Unable to analyze research tables"
        ) from error

    finally:
        await file.close()


@router.post("/report")
async def generate_research_report(file: UploadFile = File(...)):

    try:

        content = await read_pdf_upload(file)

        # Step 1: Extract PDF text
        extracted_data = await asyncio.to_thread(
            extract_pdf_text,
            content
        )

        pages = extracted_data["pages"]

        # Step 2: Extract tables
        tables = await asyncio.to_thread(
            extract_pdf_tables,
            content
        )

        # Step 3: Detect research sections using table information
        sections = extract_sections(
            pages,
            tables
        )

        # Step 4: Extract and validate research information
        verified_extraction, validated_count, rejected_count = (
            await get_verified_research(pages, tables)
        )

        experiment_config = build_experiment_config(
            verified_extraction,
            pages
        )

        # Step 5: Analyze extracted tables
        table_analysis = await asyncio.to_thread(
            analyze_research_tables,
            tables
        )

        # Step 6: Generate reproducibility audit
        audit = audit_reproducibility(
            verified_extraction
        )

        analyzed_tables = sum(
            1 for item in table_analysis
            if item["status"] == "analyzed"
        )
        experimental_results = build_experimental_results(
            tables,
            table_analysis
        )
        logger.info(
            "Research report generated for %s",
            file.filename
        )

        return {
            "experimental_result_count": len(experimental_results),
            "experimental_results": experimental_results,
            "filename": file.filename,
            "total_pages": extracted_data["total_pages"],
            "detected_sections": len(sections),
            "sections": sections,
            "research_extraction": verified_extraction,
            "evidence_validation": {
                "validated_claims": validated_count,
                "rejected_claims": rejected_count
            },
            "experiment_config": experiment_config,
            "table_analysis": {
                "total_tables": len(tables),
                "analyzed_tables": analyzed_tables,
                "tables": tables,
                "analysis": table_analysis
            },
            "reproducibility_audit": audit
        }

    except HTTPException:
        raise

    except Exception as error:

        logger.exception(
            "Unified research report generation failed"
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to generate research report"
        ) from error

    finally:
        await file.close()
