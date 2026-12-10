
from tkinter import Tk, filedialog

from backend.app.services.pdf_service import extract_pdf_text
from backend.app.services.section_service import identify_section


root = Tk()
root.withdraw()

pdf_path = filedialog.askopenfilename(
    title="Select the Transformer research paper",
    filetypes=[("PDF Files", "*.pdf")]
)

root.destroy()

if not pdf_path:
    print("No PDF selected. Exiting.")
    raise SystemExit(0)

print("\nSelected PDF:", pdf_path)
print("Extracting PDF text...")

with open(pdf_path, "rb") as file:
    pdf_data = extract_pdf_text(file.read())

pages = pdf_data["pages"]

print("Total pages:", len(pages))

for page in pages:
    page_number = page["page_number"]

    if page_number not in [8, 10]:
        continue

    lines = page["text"].splitlines()

    print("\n" + "=" * 65)
    print("PAGE:", page_number)
    print("=" * 65)

    for index, line in enumerate(lines):
        section = identify_section(line)

        if section:
            print("\nDETECTED:", section.upper())
            print("HEADING:", repr(line.strip()))

            start = max(0, index - 2)
            end = min(len(lines), index + 4)

            for position in range(start, end):
                print(" ", lines[position].strip())

print("\nDiagnostic completed!")
