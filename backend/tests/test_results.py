
from backend.app.services.results_service import extract_metric_results


def test_bleu_score():

    pages = [{
        "page_number": 1,
        "text": "Our model achieves 28.4 BLEU on the WMT 2014 dataset."
    }]

    results = extract_metric_results(pages)

    assert any(
        item.value == "BLEU: 28.4"
        for item in results
    )


def test_f1_score():

    pages = [{
        "page_number": 2,
        "text": "The model achieved an F1 score of 93.3."
    }]

    results = extract_metric_results(pages)

    assert any(
        item.value == "F1-SCORE: 93.3"
        for item in results
    )


def test_ignore_year():

    pages = [{
        "page_number": 1,
        "text": "BLEU was evaluated using the WMT 2014 dataset."
    }]

    results = extract_metric_results(pages)

    assert results == []


def test_ignore_citation_number():

    pages = [{
        "page_number": 1,
        "text": "Precision [5] is discussed in previous research."
    }]

    results = extract_metric_results(pages)

    assert results == []


def test_ignore_unrelated_numbers():

    pages = [{
        "page_number": 1,
        "text": "The experiment was conducted in 2023 using five models."
    }]

    results = extract_metric_results(pages)

    assert results == []


def test_preserve_evidence():

    sentence = "Our model achieves 28.4 BLEU on the WMT 2014 dataset."

    pages = [{
        "page_number": 3,
        "text": sentence
    }]

    results = extract_metric_results(pages)

    assert results[0].evidence == sentence
    assert results[0].page_number == 3
