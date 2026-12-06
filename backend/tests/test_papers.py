
import fitz

from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)


def create_sample_pdf():

    document = fitz.open()

    page = document.new_page()

    page.insert_text(
        (72, 72),
        "ReproLab AI Research Paper"
    )

    pdf_bytes = document.tobytes()

    document.close()

    return pdf_bytes


def test_pdf_extraction():

    pdf_bytes = create_sample_pdf()

    response = client.post(
        "/papers/extract",
        files={
            "file": (
                "sample.pdf",
                pdf_bytes,
                "application/pdf"
            )
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total_pages"] == 1

    assert "ReproLab AI Research Paper" in data["pages"][0]["text"]


def test_invalid_file():

    response = client.post(
        "/papers/extract",
        files={
            "file": (
                "sample.txt",
                b"Invalid document",
                "text/plain"
            )
        }
    )

    assert response.status_code == 400
