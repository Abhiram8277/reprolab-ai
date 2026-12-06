
from backend.app.services.table_service import (
    clean_cell,
    normalize_table
)


def test_clean_cell():

    assert clean_cell("  Accuracy   ") == "Accuracy"


def test_clean_empty_cell():

    assert clean_cell(None) == ""


def test_normalize_table():

    rows = [
        ["Model", "Accuracy", "Precision"],
        ["CNN", "91.2%", "90.1%"],
        ["ResNet", "94.5%", "93.8%"]
    ]

    result = normalize_table(rows)

    assert len(result) == 3
    assert result[0] == [
        "Model",
        "Accuracy",
        "Precision"
    ]


def test_normalize_table_with_empty_rows():

    rows = [
        ["Model", "Accuracy"],
        ["CNN", "91.2%"],
        ["", ""],
        [None, None]
    ]

    result = normalize_table(rows)

    assert len(result) == 2
