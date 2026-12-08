
from backend.app.services.table_analysis_service import (
    analyze_comparison_table,
    analyze_research_tables
)


def test_best_accuracy_model():

    table = {
        "page_number": 4,
        "headers": ["Model", "Accuracy"],
        "rows": [
            ["CNN", "91.2%"],
            ["ResNet", "94.5%"],
            ["Proposed", "97.2%"]
        ]
    }

    result = analyze_comparison_table(table)

    assert result["status"] == "analyzed"
    assert result["best_models"][0]["model"] == "Proposed"
    assert result["best_models"][0]["score"] == 97.2


def test_lowest_loss_model():

    table = {
        "page_number": 5,
        "headers": ["Model", "Loss"],
        "rows": [
            ["CNN", "0.35"],
            ["ResNet", "0.21"],
            ["Proposed", "0.12"]
        ]
    }

    result = analyze_comparison_table(table)

    assert result["status"] == "analyzed"
    assert result["best_models"][0]["model"] == "Proposed"


def test_skip_ambiguous_metric_header():

    table = {
        "page_number": 6,
        "headers": ["Model", "BLEU EN-DE EN-FR"],
        "rows": [
            ["Transformer", "27.3 28.4"]
        ]
    }

    result = analyze_comparison_table(table)

    assert result["status"] == "skipped"


def test_analyze_multiple_tables():

    tables = [
        {
            "page_number": 4,
            "headers": ["Model", "F1-score"],
            "rows": [
                ["Model A", "90.0"],
                ["Model B", "95.0"]
            ]
        }
    ]

    result = analyze_research_tables(tables)

    assert len(result) == 1
    assert result[0]["best_models"][0]["model"] == "Model B"


def test_compound_f1_header():

    table = {
        "page_number": 10,
        "headers": [
            "Parser",
            "Training",
            "WSJ 23 F1"
        ],
        "rows": [
            [
                "Transformer (4 layers)",
                "WSJ only, discriminative",
                "91.3"
            ],
            [
                "Transformer (4 layers)",
                "semi-supervised",
                "92.7"
            ]
        ]
    }

    result = analyze_comparison_table(table)

    assert result["status"] == "analyzed"
    assert result["best_models"][0]["metric"] == "f1-score"
    assert result["best_models"][0]["score"] == 92.7


def test_model_score_attribution():

    table = {
        "page_number": 5,
        "headers": ["Model", "Accuracy"],
        "rows": [
            ["CNN", "91.2%"],
            ["ResNet", "94.5%"],
            ["Proposed", "97.2%"]
        ]
    }

    result = analyze_comparison_table(table)

    assert result["status"] == "analyzed"
    assert result["best_models"][0]["models"] == ["Proposed"]
    assert result["best_models"][0]["best_score"] == 97.2


def test_tied_best_models():

    table = {
        "page_number": 5,
        "headers": ["Model", "F1-score"],
        "rows": [
            ["Model A", "95.0"],
            ["Model B", "95.0"]
        ]
    }

    result = analyze_comparison_table(table)

    assert len(result["best_models"][0]["models"]) == 2


def test_reject_merged_score_cell():

    table = {
        "page_number": 8,
        "headers": ["Model", "BLEU"],
        "rows": [
            ["Transformer", "27.3 28.4"]
        ]
    }

    result = analyze_comparison_table(table)

    assert result["status"] == "skipped"
    assert len(result["rejected_rows"]) == 1


def test_dataset_from_metric_header():

    table = {
        "page_number": 5,
        "headers": ["Model", "CIFAR-10 Accuracy"],
        "rows": [
            ["CNN", "91.2"],
            ["ResNet", "94.5"],
            ["Proposed", "97.2"]
        ]
    }

    result = analyze_comparison_table(table)

    assert result["status"] == "analyzed"
    assert result["comparisons"][0]["dataset"] == "CIFAR-10"
    assert result["comparisons"][0]["score"] == 91.2
    assert result["best_models"][0]["dataset"] == "CIFAR-10"


def test_dataset_from_separate_column():

    table = {
        "page_number": 6,
        "headers": ["Model", "Dataset", "Accuracy"],
        "rows": [
            ["CNN", "CIFAR-10", "91.2"],
            ["ResNet", "ImageNet", "78.6"]
        ]
    }

    result = analyze_comparison_table(table)

    assert result["status"] == "analyzed"
    assert result["comparisons"][0]["dataset"] == "CIFAR-10"
    assert result["comparisons"][1]["dataset"] == "ImageNet"


def test_result_contains_page_and_evidence():

    table = {
        "page_number": 8,
        "headers": ["Model", "Accuracy"],
        "rows": [
            ["CNN", "91.2"]
        ]
    }

    result = analyze_comparison_table(table)

    comparison = result["comparisons"][0]

    assert comparison["page_number"] == 8
    assert comparison["evidence"] == "Model: CNN | Accuracy: 91.2"
    assert comparison["evidence_source"] == "research_table"


def test_reject_multiple_bleu_directions():

    table = {
        "page_number": 8,
        "headers": ["Model", "BLEU EN-DE EN-FR"],
        "rows": [
            ["ByteNet [18]", "23.75"]
        ]
    }

    result = analyze_comparison_table(table)

    assert result["status"] == "skipped"
    assert len(result["comparisons"]) == 0
    assert len(result["rejected_rows"]) == 1


def test_extract_experimental_setting():

    table = {
        "page_number": 10,
        "headers": [
            "Parser",
            "Training",
            "WSJ 23 F1"
        ],
        "rows": [
            [
                "Transformer (4 layers)",
                "semi-supervised",
                "92.7"
            ]
        ]
    }

    result = analyze_comparison_table(table)

    comparison = result["comparisons"][0]

    assert comparison["experimental_setting"] == "semi-supervised"
    assert comparison["dataset"] == "Wall Street Journal (WSJ)"


def test_preserve_different_experimental_settings():

    table = {
        "page_number": 10,
        "headers": [
            "Parser",
            "Training",
            "WSJ 23 F1"
        ],
        "rows": [
            [
                "Transformer (4 layers)",
                "WSJ only, discriminative",
                "91.3"
            ],
            [
                "Transformer (4 layers)",
                "semi-supervised",
                "92.7"
            ]
        ]
    }

    result = analyze_comparison_table(table)

    assert len(result["comparisons"]) == 2

    assert (
        result["comparisons"][0]["experimental_setting"]
        == "WSJ only, discriminative"
    )

    assert (
        result["comparisons"][1]["experimental_setting"]
        == "semi-supervised"
    )
