from pathlib import Path
from datetime import datetime, date
import pdfplumber
from parse_order_paper import (
    Hyperlink,
    OrderPaperParagraph,
    parse_business
)
import re
import sys
import json


PARAGRAPH_GAP = 3.5
WH_HEADING = "business today: westminster hall"
END_HEADINGS = {
    "written statements",
    "committees meeting today",
    "announcements",
    "further information",
    "order paper: future business",
    "future business"
}

def build_paragraph(page, lines) -> OrderPaperParagraph:
    text = " ".join(line["text"].strip() for line in lines)

    top = min(line["top"] for line in lines)
    bottom = max(line["bottom"] for line in lines)

    hyperlinks = []

    for link in sorted(
        page.hyperlinks,
        key=lambda link: (link["top"], link["x0"])
    ):
        centre = (link["top"] + link["bottom"]) / 2

        if top <= centre <= bottom:
            bounding_box = (
                link["x0"],
                link["top"],
                link["x1"],
                link["bottom"]
            )

            linked_text = page.crop(bounding_box).extract_text()

            if linked_text and link.get("uri"):
                hyperlinks.append(
                    Hyperlink(
                        text=" ".join(linked_text.split()),
                        url=link["uri"]
                    )
                )

    return OrderPaperParagraph(
        text=text,
        hyperlinks=hyperlinks
    )


def reconstruct_paragraphs(page) -> list[OrderPaperParagraph]:
    paragraphs = []
    current_lines = []
    previous_bottom = None

    for line in page.extract_text_lines():
        top = line["top"]
        bottom = line["bottom"]

        if previous_bottom is not None:
            gap = top - previous_bottom

            if gap > PARAGRAPH_GAP:
                paragraphs.append(
                    build_paragraph(page, current_lines)
                )
                current_lines = []

        current_lines.append(line)
        previous_bottom = bottom

    if current_lines:
        paragraphs.append(
            build_paragraph(page, current_lines)
        )

    return paragraphs


def normalise_paragraph(paragraph):
    labels = {
        "notes:": "Notes:",
        "relevant documents:": "Relevant Documents:"
    }

    text = labels.get(
        paragraph.text.casefold(),
        paragraph.text
    )

    return OrderPaperParagraph(
        text=text,
        hyperlinks=paragraph.hyperlinks
    )

def is_running_header(text: str) -> bool:
    date_pattern = (
        r"(?:Monday|Tuesday|Wednesday|Thursday|Friday|"
        r"Saturday|Sunday) \d{1,2} [A-Za-z]+ \d{4}"
    )

    pattern = (
        rf"^(?:"
        rf"{date_pattern} .+ \d+"
        rf"|"
        rf"\d+ .+ {date_pattern}"
        rf")$"
    )

    return bool(re.fullmatch(pattern, text, re.IGNORECASE))

def find_westminster_hall_page(pdf) -> int:
    for index, page in enumerate(pdf.pages):
        text = page.extract_text() or ""

        for line in text.splitlines():
            if line.strip().casefold() == WH_HEADING:
                return index

    raise ValueError("Westminster Hall section not found.")

def extract_pdf_westminster_hall_paragraphs(
    pdf,
    start_page: int | None = None
) -> list[OrderPaperParagraph]:

    if start_page is None:
        start_page = find_westminster_hall_page(pdf)

    paragraphs = []
    found_heading = False

    for page_index in range(start_page, len(pdf.pages)):
        page = pdf.pages[page_index]
        page_paragraphs = reconstruct_paragraphs(page)

        for index, paragraph in enumerate(page_paragraphs):
            text = paragraph.text.casefold()

            if index == 0 and is_running_header(paragraph.text):
                continue

            if text == WH_HEADING:
                found_heading = True
                continue

            if not found_heading:
                continue

            if text in END_HEADINGS:
                return paragraphs

            if text == "order of business":
                continue

            paragraphs.append(
                normalise_paragraph(paragraph)
            )

    raise ValueError(
        "Could not identify the end of the Westminster Hall section."
    )

def extract_pdf_sitting_date(page) -> date:
    text = page.extract_text() or ""
    lines = text.splitlines()

    if not lines or not is_running_header(lines[0]):
        raise ValueError("Could not identify the PDF running header.")

    match = re.search(
        r"\b\d{1,2} [A-Za-z]+ \d{4}\b",
        lines[0]
    )

    if not match:
        raise ValueError("Could not find sitting date in PDF.")

    return datetime.strptime(
        match.group(),
        "%d %B %Y"
    ).date()

# Correcting MP name capitalisation

def load_member_names() -> dict[str, str]:
    path = Path(__file__).resolve().parents[1] / "data" / "members.json"

    if not path.exists():
        print("Warning: Members reference file not found.")
        return {}

    data = json.loads(path.read_text(encoding="utf-8"))

    return {
        member["name"].casefold(): member["name"]
        for member in data["members"]
    }

def correct_member_name(name: str, member_names: dict[str, str]) -> str:
    member, separator, qualification = name.partition(",")

    member = member.strip()

    declaration = ""

    if member.casefold().endswith(" [r]"):
        member = member[:-4].strip()
        declaration = " [R]"

    corrected = member_names.get(member.casefold())

    if corrected is None:
        print(f"Warning: Could not verify capitalisation of {member}")
        return name

    return corrected + declaration + separator + qualification

def load_pdf_order_paper(source):
    with pdfplumber.open(source) as pdf:
        start_page = find_westminster_hall_page(pdf)

        sitting_date = extract_pdf_sitting_date(
            pdf.pages[start_page]
        )

        paragraphs = extract_pdf_westminster_hall_paragraphs(
            pdf,
            start_page
        )

    debates, statements = parse_business(paragraphs)

    member_names = load_member_names()

    if member_names:
        for debate in debates:
            debate.mover = correct_member_name(
                debate.mover,
                member_names
            )

        for statement in statements:
            statement.member = correct_member_name(
                statement.member,
                member_names
            )

    return sitting_date, debates, statements

def main():
    if len(sys.argv) > 1:
        pdf_path = Path(sys.argv[1])
    else:
        pdf_path = Path("samples/orderpaper_pdf_only.pdf")

    sitting_date, debates, statements = load_pdf_order_paper(
        pdf_path
    )

    print("Sitting Date:", sitting_date.strftime("%A %d %B %Y"))

    print("Number of debates:", len(debates))
    print("Number of statements:", len(statements))

    for debate in debates:
        print()
        print("Time:", debate.time)
        print("Motion:", debate.motion)
        print("Mover:", debate.mover)

        print("Motion Links:")

        for hyperlink in debate.motion_links:
            print("  Link text:", hyperlink.text)
            print("  URL:", hyperlink.url)

        print("Relevant Documents:")

        for document in debate.relevant_documents:
            print(" ", document.text)

            for hyperlink in document.hyperlinks:
                print("    Link text:", hyperlink.text)
                print("    URL:", hyperlink.url)

        print("Backbench Business:", debate.backbench_business)

if __name__ == "__main__":
    main()