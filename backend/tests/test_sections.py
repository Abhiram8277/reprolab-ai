
from backend.app.services.section_service import (
    identify_section,
    extract_sections
)


def test_identify_abstract():

    assert identify_section("ABSTRACT") == "abstract"


def test_identify_methodology():

    assert identify_section("2 Methodology") == "methodology"


def test_identify_conclusion():

    assert identify_section("Conclusion") == "conclusion"


def test_extract_sections():

    pages = [
        {
            "page_number": 1,
            "text": "ABSTRACT\nThis is a research paper.\n"
        },
        {
            "page_number": 2,
            "text": "1 Introduction\nThis is the introduction.\n"
        }
    ]

    sections = extract_sections(pages)

    assert len(sections) == 2

    assert sections[0]["section_name"] == "abstract"

    assert sections[1]["section_name"] == "introduction"
