
from backend.app.api.papers import build_experimental_results


def test_build_experimental_results():

    tables = [
        {
            "page_number": 5,
            "table_number": 1,
            "caption": "Model Performance"
        }
    ]

    analysis = [
        {
            "status": "analyzed",
            "comparisons": [
                {
                    "model": "Proposed",
                    "dataset": "CIFAR-10",
                    "metric": "accuracy",
                    "score": 97.2,
                    "page_number": 5,
                    "evidence": "Model: Proposed | Accuracy: 97.2",
                    "evidence_source": "research_table"
                }
            ]
        }
    ]

    result = build_experimental_results(
        tables,
        analysis
    )

    assert len(result) == 1
    assert result[0]["model"] == "Proposed"
    assert result[0]["dataset"] == "CIFAR-10"
    assert result[0]["metric"] == "accuracy"
    assert result[0]["score"] == 97.2
    assert result[0]["page_number"] == 5
    assert result[0]["table_number"] == 1


def test_skip_unanalyzed_tables():

    tables = [
        {
            "page_number": 5,
            "table_number": 1
        }
    ]

    analysis = [
        {
            "status": "skipped",
            "comparisons": []
        }
    ]

    result = build_experimental_results(
        tables,
        analysis
    )

    assert result == []


def test_preserve_unknown_dataset():

    tables = [
        {
            "page_number": 7,
            "table_number": 2
        }
    ]

    analysis = [
        {
            "status": "analyzed",
            "comparisons": [
                {
                    "model": "CNN",
                    "dataset": None,
                    "metric": "accuracy",
                    "score": 91.2,
                    "page_number": 7,
                    "evidence": "Model: CNN | Accuracy: 91.2",
                    "evidence_source": "research_table"
                }
            ]
        }
    ]

    result = build_experimental_results(
        tables,
        analysis
    )

    assert result[0]["dataset"] is None
