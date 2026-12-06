
from backend.app.services.results_service import extract_metric_results


def test_extract_accuracy():

    pages = [
        {
            "page_number": 4,
            "text": "Our proposed model achieved an accuracy of 96.4%."
        }
    ]

    results = extract_metric_results(pages)

    assert len(results) == 1
    assert results[0].value == "ACCURACY: 96.4%"
    assert results[0].page_number == 4


def test_extract_multiple_metrics():

    pages = [
        {
            "page_number": 5,
            "text": "The model achieved precision of 95.2% and recall of 93.8%."
        }
    ]

    results = extract_metric_results(pages)

    assert len(results) == 2


def test_ignore_sentences_without_numbers():

    pages = [
        {
            "page_number": 2,
            "text": "The model achieved excellent accuracy."
        }
    ]

    results = extract_metric_results(pages)

    assert results == []


def test_preserve_evidence():

    sentence = "The classifier achieved an F1-score of 94.8%."

    pages = [
        {
            "page_number": 7,
            "text": sentence
        }
    ]

    results = extract_metric_results(pages)

    assert results[0].evidence == sentence
    assert results[0].page_number == 7
