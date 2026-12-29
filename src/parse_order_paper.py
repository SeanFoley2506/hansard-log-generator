from pathlib import Path
from bs4 import BeautifulSoup
import re
from dataclasses import dataclass, field
from datetime import datetime
import sys
import requests

TIME_RE = re.compile(r"^\d{1,2}\.\d{2}(am|pm)$", re.IGNORECASE)

@dataclass
class Hyperlink:
    text: str
    url: str


@dataclass
class OrderPaperParagraph:
    text: str
    hyperlinks: list[Hyperlink] = field(default_factory=list)


@dataclass
class Debate:
    time: str
    motion: str
    mover: str
    motion_links: list[Hyperlink] = field(default_factory=list)
    relevant_documents: list[OrderPaperParagraph] = field(default_factory=list)
    backbench_business: bool = False


def find_westminster_hall_heading(html: str):
    soup = BeautifulSoup(html, "html.parser")

    heading = soup.find(
        lambda tag:
        tag.name in ("h2", "h3")
        and tag.get_text(" ", strip=True) == "Business Today: Westminster Hall"
    )

    return heading


def fetch_html(url: str):
    response = requests.get(url, timeout=30)

    response.raise_for_status()

    response.encoding = "utf-8"

    return response.text


def extract_sitting_date(html: str):
    soup = BeautifulSoup(html, "html.parser")

    title = soup.title.get_text(strip=True)

    date_text = title.removeprefix("Order Paper for ")

    sitting_date = datetime.strptime(date_text, "%d %B %Y").date()

    return sitting_date


def clean_text(text: str):
    text = re.sub(r"\s+([,.;:!?])", r"\1", text)

    return text


def extract_westminster_hall_paragraphs(html: str):
    soup = BeautifulSoup(html, "html.parser")

    heading = soup.find(
        lambda tag:
        tag.name in ("h2", "h3")
        and tag.get_text(" ", strip=True) == "Business Today: Westminster Hall"
    )

    if heading is None:
        return []

    paragraphs = []

    for element in heading.find_all_next():
        if element.name in ("h2", "h3"):
            break

        if element.name != "p":
            continue

        text = element.get_text(" ", strip=True)
        text = clean_text(text)

        if not text:
            continue

        hyperlinks = []

        for link in element.find_all("a", href=True):
            hyperlink = Hyperlink(
                text=link.get_text(" ", strip=True),
                url=link["href"],
            )

            hyperlinks.append(hyperlink)

        paragraph = OrderPaperParagraph(
            text=text,
            hyperlinks=hyperlinks,
        )

        paragraphs.append(paragraph)

    return paragraphs


def parse_debates(paragraphs):
    debates = []

    for index, paragraph in enumerate(paragraphs):
        line = paragraph.text

        if TIME_RE.match(line):
            if index + 1 >= len(paragraphs):
                continue

            debate_paragraph = paragraphs[index + 1]
            debate_line = debate_paragraph.text

            if ":" not in debate_line:
                continue

            motion, mover = debate_line.rsplit(":", 1)

            motion_links = [
                hyperlink
                for hyperlink in debate_paragraph.hyperlinks
                if hyperlink.text and hyperlink.text in motion
            ]

            debate = Debate(
                time=line,
                motion=motion.strip(),
                mover=mover.strip(),
                motion_links=motion_links
            )

            debates.append(debate)

        elif line == "Relevant Documents:" and debates:
            debates[-1].relevant_documents = extract_relevant_documents(
                paragraphs, index
            )

        elif line == "The subjects for these debates were determined by the Backbench Business Committee.":
            for debate in debates:
                debate.backbench_business = True

    return debates

def extract_relevant_documents(paragraphs, start_index):
    documents = []

    for paragraph in paragraphs[start_index + 1:]:
        line = paragraph.text

        if TIME_RE.match(line):
            break

        if line == "Notes:":
            break

        documents.append(paragraph)

    return documents


def main():
    
    if len(sys.argv) > 1:
        source = sys.argv[1]
    else:
        source = "samples/orderpaper.html"

    if source.startswith(("https://", "http://")):
        html = fetch_html(source)
    else:
        html_path = Path(source)
        html = html_path.read_text(encoding="utf-8")

    sitting_date = extract_sitting_date(html)
    print("Sitting Date:", sitting_date.strftime("%A %d %B %Y"))

    paragraphs = extract_westminster_hall_paragraphs(html)

    debates = parse_debates(paragraphs)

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