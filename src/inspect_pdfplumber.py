import pdfplumber
from pathlib import Path
import sys
from parse_pdf_order_paper import find_westminster_hall_page

def main():
    pdf_path = Path(sys.argv[1])

    with pdfplumber.open(pdf_path) as pdf:
        page_index = find_westminster_hall_page(pdf)
        page = pdf.pages[page_index]

        print("Westminster Hall page:", page_index + 1)

        print("EXTRACTED TEXT:\n")
        print(page.extract_text())

        print("\nLINE POSITIONS:\n")

        previous_bottom = None

        for line in page.extract_text_lines():
            top = line["top"]
            bottom = line["bottom"]
            left = line["x0"]

            if previous_bottom is None:
                gap = 0
            else:
                gap = top - previous_bottom

            print(
                f"Top: {top:.1f} | "
                f"Left: {left:.1f} | "
                f"Gap: {gap:.1f} | "
                f"{line['text']}"
            )

            previous_bottom = bottom

        print("\nHYPERLINKS:\n")

        for hyperlink in page.hyperlinks:
            bounding_box = (
                hyperlink["x0"],
                hyperlink["top"],
                hyperlink["x1"],
                hyperlink["bottom"]
            )

            linked_text = page.crop(bounding_box).extract_text()

            print("Text:", linked_text)
            print("URL:", hyperlink["uri"])
            print()


if __name__ == "__main__":
    main()