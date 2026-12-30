from pathlib import Path
from bs4 import BeautifulSoup
import re
from dataclasses import dataclass, field
from datetime import datetime
import sys
import requests

TIME_RE = re.compile(r"^\d{1,2}\.\d{2}(am|pm)$", re.IGNORECASE)

# Dataclasses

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


@dataclass
class SelectCommitteeStatement:
    time: str
    title: str
    committee: str
    member: str
    relevant_documents: list[OrderPaperParagraph] = field(
        default_factory=list
    )

#Actual parsing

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


def parse_select_committee_statement(time, description, member):
    pattern = (
        r"^Select Committee Statement on (?:the )?"
        r"(?P<committee>.+?)[’']s "
        r"(?P<subject>.+)$"
    )

    match = re.match(pattern, description, re.IGNORECASE)

    if not match:
        raise ValueError(
            f"Unrecognised Select Committee statement: {description}"
        )

    committee = match.group("committee")
    subject = match.group("subject")

    title = re.sub(
        r"^(?:inquiry on|inquiry into|report on)\s+",
        "",
        subject,
        flags=re.IGNORECASE
    )

    return SelectCommitteeStatement(
        time=time,
        title=title,
        committee=committee,
        member=member
    )


def parse_business(paragraphs):
    debates = []
    statements = []

    current_item = None

    for index, paragraph in enumerate(paragraphs):
        line = paragraph.text

        if TIME_RE.match(line):
            current_item = None

            if index + 1 >= len(paragraphs):
                continue

            debate_paragraph = paragraphs[index + 1]
            debate_line = debate_paragraph.text

            if ":" not in debate_line:
                continue

            description, member = debate_line.rsplit(":", 1)

            description = description.strip()
            member = member.strip()

            if description.lower().startswith(
                "select committee statement"
            ):
                statement = parse_select_committee_statement(
                    line,
                    description,
                    member
                )

                statements.append(statement)
                current_item = statement

            else:
                motion_links = [
                    hyperlink
                    for hyperlink in debate_paragraph.hyperlinks
                    if hyperlink.text
                    and hyperlink.text in description
                ]

                debate = Debate(
                    time=line,
                    motion=description,
                    mover=member,
                    motion_links=motion_links
                )

                debates.append(debate)
                current_item = debate

        elif line == "Relevant Documents:":
            if current_item is not None:
                current_item.relevant_documents = (
                    extract_relevant_documents(paragraphs, index)
                )

        elif (
            "The subjects for these debates were determined "
            "by the Backbench Business Committee."
        ) in line:
            for debate in debates:
                debate.backbench_business = True

    return debates, statements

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


def load_order_paper(source):
    if source.startswith(("https://", "http://")):
        html = fetch_html(source)
    else:
        html_path = Path(source)
        html = html_path.read_text(encoding="utf-8")

    sitting_date = extract_sitting_date(html)

    paragraphs = extract_westminster_hall_paragraphs(html)

    debates, statements = parse_business(paragraphs)

    return sitting_date, debates, statements


def main():
    if len(sys.argv) > 1:
        source = sys.argv[1]
    else:
        source = "samples/orderpaper.html"

    sitting_date, debates, statements = load_order_paper(source)

    print("Sitting Date:", sitting_date.strftime("%A %d %B %Y"))

    for statement in statements:
        print()
        print("Select Committee Statement")
        print("Time:", statement.time)
        print("Title:", statement.title)
        print("Committee:", statement.committee)
        print("Member:", statement.member)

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