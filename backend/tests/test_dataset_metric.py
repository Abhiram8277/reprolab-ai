
from backend.app.services.dataset_metric_service import (
    extract_datasets,
    extract_evaluation_metrics
)


def test_dataset_extraction():
    pages = [
        {
            "page_number": 1,
            "text": "We trained our model on the WMT 2014 English-German dataset."
        }
    ]

    results = extract_datasets(pages)

    assert len(results) > 0
    assert any("WMT" in item["value"] for item in results)


def test_metric_extraction():
    pages = [
        {
            "page_number": 1,
            "text": "Our model achieved a BLEU score of 28.4."
        }
    ]

    results = extract_evaluation_metrics(pages)

    assert any(item["value"] == "BLEU" for item in results)


def test_empty_pages():
    pages = [
        {
            "page_number": 1,
            "text": "This paper introduces a new architecture."
        }
    ]

    assert extract_datasets(pages) == []
    assert extract_evaluation_metrics(pages) == []
