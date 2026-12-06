
import fitz


def extract_pdf_text(pdf_bytes: bytes):

    document = fitz.open(
        stream=pdf_bytes,
        filetype="pdf"
    )

    try:
        pages = []

        for page_number, page in enumerate(document, start=1):

            page_text = page.get_text("text")

            pages.append({
                "page_number": page_number,
                "text": page_text.strip()
            })

        return {
            "total_pages": len(document),
            "pages": pages
        }

    finally:
        document.close()
