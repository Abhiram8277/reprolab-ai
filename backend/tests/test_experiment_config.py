
from backend.app.schemas.research import (
    EvidenceItem,
    ResearchExtraction
)

from backend.app.services.experiment_config_service import (
    build_experiment_config,
    categorize_hyperparameter
)


def test_categorize_hyperparameter():

    assert categorize_hyperparameter(
        "Adam optimizer"
    ) == "optimizer"

    assert categorize_hyperparameter(
        "batch size 32"
    ) == "batch_size"

    assert categorize_hyperparameter(
        "learning rate 0.001"
    ) == "learning_rate"


def test_build_experiment_config():

    extraction = ResearchExtraction(
        methods=[
            EvidenceItem(
                value="Transformer",
                page_number=3,
                evidence="We use a Transformer architecture."
            )
        ],
        datasets=[
            EvidenceItem(
                value="WMT 2014",
                page_number=4,
                evidence="Experiments use WMT 2014."
            )
        ],
        hyperparameters=[
            EvidenceItem(
                value="Adam optimizer",
                page_number=5,
                evidence="We use Adam optimizer."
            ),
            EvidenceItem(
                value="batch size 32",
                page_number=5,
                evidence="Batch size is 32."
            )
        ],
        evaluation_metrics=[
            EvidenceItem(
                value="BLEU",
                page_number=6,
                evidence="We evaluate using BLEU."
            )
        ]
    )

    result = build_experiment_config(extraction)

    assert result["method"] == ["Transformer"]
    assert result["dataset"] == ["WMT 2014"]

    assert "optimizer" in result["hyperparameters"]
    assert "batch_size" in result["hyperparameters"]

    assert "learning_rate" in result["missing_parameters"]
    assert len(result["evidence"]) == 4


def test_missing_parameters():

    extraction = ResearchExtraction()

    result = build_experiment_config(extraction)

    assert result["hyperparameters"] == {}

    assert "optimizer" in result["missing_parameters"]
    assert "learning_rate" in result["missing_parameters"]
    assert "batch_size" in result["missing_parameters"]


from backend.app.schemas.research import EvidenceItem, ResearchExtraction
from backend.app.services.experiment_config_service import (
    build_experiment_config,
    categorize_hyperparameter
)


def test_evidence_aware_optimizer_detection():

    result = categorize_hyperparameter(
        "β1 = 0.9, β2 = 0.98",
        "We used the Adam optimizer."
    )

    assert result == "optimizer"


def test_learning_rate_detection():

    assert categorize_hyperparameter(
        "lr = 0.001"
    ) == "learning_rate"


def test_dataset_deduplication():

    extraction = ResearchExtraction(
        datasets=[
            EvidenceItem(
                value="WMT 2014",
                page_number=1,
                evidence="WMT 2014 dataset."
            ),
            EvidenceItem(
                value="WMT\n2014",
                page_number=2,
                evidence="WMT 2014 dataset."
            )
        ]
    )

    result = build_experiment_config(extraction)

    assert result["dataset"] == ["WMT 2014"]


def test_optimizer_extracted_from_evidence():

    extraction = ResearchExtraction(
        hyperparameters=[
            EvidenceItem(
                value="β1 = 0.9, β2 = 0.98",
                page_number=7,
                evidence="We used the Adam optimizer."
            )
        ]
    )

    result = build_experiment_config(extraction)

    assert "optimizer" in result["hyperparameters"]
    assert result["hyperparameters"]["optimizer"][0]["value"] == (
        "β1 = 0.9, β2 = 0.98"
    )
    assert "optimizer" not in result["missing_parameters"]


from backend.app.services.experiment_config_service import (
    extract_explicit_hyperparameters,
    build_experiment_config
)

from backend.app.schemas.research import ResearchExtraction


def test_extract_adam_optimizer():

    pages = [{
        "page_number": 7,
        "text": "We used the Adam optimizer [20] with β1 = 0.9, β2 = 0.98 and ϵ = 10−9."
    }]

    result = extract_explicit_hyperparameters(pages)

    assert any(
        "Adam optimizer" in item.value
        for item in result
    )


def test_extract_warmup_steps():

    pages = [{
        "page_number": 7,
        "text": "We used warmup_steps = 4000."
    }]

    result = extract_explicit_hyperparameters(pages)

    assert any(
        "warmup_steps" in item.value
        for item in result
    )


def test_extract_batch_tokens():

    pages = [{
        "page_number": 7,
        "text": "Each training batch contained a set of sentence pairs containing approximately 25000 source tokens and 25000 target tokens."
    }]

    result = extract_explicit_hyperparameters(pages)

    assert any(
        "source tokens" in item.value
        for item in result
    )


def test_extract_training_steps():

    pages = [{
        "page_number": 7,
        "text": "We trained the base models for a total of 100,000 steps or 12 hours."
    }]

    result = extract_explicit_hyperparameters(pages)

    assert any(
        "100,000 steps" in item.value
        for item in result
    )


def test_extract_dropout():

    pages = [{
        "page_number": 8,
        "text": "For the base model, we use a rate of Pdrop = 0.1."
    }]

    result = extract_explicit_hyperparameters(pages)

    assert any(
        "Pdrop" in item.value
        for item in result
    )


def test_build_config_with_pdf_pages():

    pages = [{
        "page_number": 7,
        "text": "We used the Adam optimizer [20] with β1 = 0.9, β2 = 0.98 and ϵ = 10−9. We used warmup_steps = 4000."
    }]

    extraction = ResearchExtraction()

    result = build_experiment_config(
        extraction,
        pages
    )

    assert "optimizer" in result["hyperparameters"]
    assert "scheduler" in result["hyperparameters"]
