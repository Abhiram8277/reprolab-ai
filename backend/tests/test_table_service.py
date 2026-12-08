
from backend.app.services.table_service import (
    clean_cell,
    normalize_table,
    identify_header_row
)


def test_clean_cell():

    assert clean_cell("  Model   A  ") == "Model A"


def test_normalize_table():

    rows = [
        ["Model", "Accuracy"],
        ["CNN", "91.2"],
        ["ResNet"]
    ]

    result = normalize_table(rows)

    assert result[2] == ["ResNet", ""]


def test_identify_header_row():

    rows = [
        ["Experiment Results", "2024"],
        ["Model", "Accuracy"],
        ["CNN", "91.2"]
    ]

    assert identify_header_row(rows) == 1


def test_identify_header_row_without_keywords():

    rows = [
        ["Method A", "91.2"],
        ["Method B", "94.5"]
    ]

    assert identify_header_row(rows) == 0
