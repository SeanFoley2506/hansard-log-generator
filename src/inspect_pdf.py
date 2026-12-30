from pathlib import Path
from pypdf import PdfReader
import re


def main():
    pdf_path = Path("samples/orderpaper_pdf_only.pdf")
    reader = PdfReader(pdf_path)

    print("Number of pages:", len(reader.pages))

    for index, page in enumerate(reader.pages):
        text = page.extract_text() or ""

        if re.search(
            r"Business\s+Today\s*:\s*Westminster\s+Hall",
            text,
            re.IGNORECASE
        ):
            print()
            print("Heading found on page:", index + 1)
            print(text)
            print("\nLAYOUT MODE:\n")
            print(page.extract_text(extraction_mode="layout"))

            print("\nHYPERLINKS:\n")

            for annotation in page.annotations or []:
                obj = annotation.get_object()

                if obj.get("/Subtype") == "/Link":
                    action = obj.get("/A")

                    if action:
                        action = action.get_object()
                        print("URL:", action.get("/URI"))
                        print("Position:", obj.get("/Rect"))


if __name__ == "__main__":
    main()