
from backend.app.services.audit_service import audit_reproducibility
from backend.app.schemas.research import ResearchExtraction, EvidenceItem

def test_complete_research_extraction():
    extraction = ResearchExtraction(
        methods=[EvidenceItem(value="CNN", page_number=2, evidence="We use CNN")],
        datasets=[EvidenceItem(value="MNIST", page_number=3, evidence="MNIST dataset")],
        hyperparameters=[EvidenceItem(value="Adam", page_number=4, evidence="Adam optimizer")],
        evaluation_metrics=[EvidenceItem(value="Accuracy", page_number=5, evidence="Accuracy metric")],
        reported_results=[EvidenceItem(value="95%", page_number=6, evidence="95% accuracy")]
    )

    result = audit_reproducibility(extraction)

    assert result["reproducibility_score"] == 100
    assert result["completed_checks"] == 5
    assert result["missing_details"] == []

def test_missing_research_details():
    extraction = ResearchExtraction()

    result = audit_reproducibility(extraction)

    assert result["reproducibility_score"] == 0
    assert result["completed_checks"] == 0
    assert result["total_checks"] == 5
    assert len(result["missing_details"]) == 5

def test_partial_research_extraction():
    extraction = ResearchExtraction(
        methods=[EvidenceItem(value="CNN", page_number=2, evidence="We use CNN")],
        datasets=[EvidenceItem(value="MNIST", page_number=3, evidence="MNIST dataset")]
    )

    result = audit_reproducibility(extraction)

    assert result["reproducibility_score"] == 40
    assert result["completed_checks"] == 2
    assert result["total_checks"] == 5
