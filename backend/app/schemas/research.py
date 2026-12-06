
from pydantic import BaseModel, Field


class EvidenceItem(BaseModel):
    value: str
    page_number: int
    evidence: str


class ResearchExtraction(BaseModel):
    research_objective: EvidenceItem | None = None

    methods: list[EvidenceItem] = Field(
        default_factory=list
    )

    datasets: list[EvidenceItem] = Field(
        default_factory=list
    )

    hyperparameters: list[EvidenceItem] = Field(
        default_factory=list
    )

    evaluation_metrics: list[EvidenceItem] = Field(
        default_factory=list
    )

    reported_results: list[EvidenceItem] = Field(
        default_factory=list
    )


class ResearchAnalysisResult(BaseModel):
    filename: str
    extraction: ResearchExtraction
    validated_claims: int
    rejected_claims: int

from pydantic import BaseModel

class AuditFinding(BaseModel):
    field: str
    issue: str
    severity: str

class ReproducibilityAudit(BaseModel):
    reproducibility_score: int
    available_details: list[str]
    missing_details: list[str]
    findings: list[AuditFinding]
    total_checks: int
    completed_checks: int
