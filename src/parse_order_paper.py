from pathlib import Path
from bs4 import BeautifulSoup
import re
from dataclasses import dataclass, field
from datetime import datetime
import sys
import requests

@dataclass
class Debate:
    time: str
    motion: str
    mover: str
    relevant_documents: list[str] = field(default_factory=list)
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


def extract_westminster_hall_text(html: str):
    soup = BeautifulSoup(html, "html.parser")

    heading = soup.find(
        lambda tag:
        tag.name in ("h2", "h3")
        and tag.get_text(" ", strip=True) == "Business Today: Westminster Hall"
    )

    if heading is None:
        return []

    lines = []

    for element in heading.find_all_next():
        if element.name in ("h2", "h3") and element is not heading:
            break

        if element.name != "p":
            continue

        text = element.get_text(" ", strip=True)
        text = clean_text(text)
        
        if text:
            lines.append(text)

    return lines


TIME_RE = re.compile(r"^\d{1,2}\.\d{2}(am|pm)$", re.IGNORECASE)


def parse_debates(lines):
    debates = []

    for index, line in enumerate(lines):
        if TIME_RE.match(line):
            if index + 1 >= len(lines):
                continue

            debate_line = lines[index + 1]

            if ":" not in debate_line:
                continue

            motion, mover = debate_line.rsplit(":", 1)

            debate = Debate(
                time=line,
                motion=motion.strip(),
                mover=mover.strip(),
            )

            debates.append(debate)

        elif line == "Relevant Documents:" and debates:
            debates[-1].relevant_documents = extract_relevant_documents(lines, index)

        elif line == "The subjects for these debates were determined by the Backbench Business Committee.":
            for debate in debates:
                debate.backbench_business = True

    return debates

def extract_relevant_documents(lines, start_index):
    documents = []

    for line in lines[start_index + 1:]:
        if TIME_RE.match(line):
            break

        if line == "Notes:":
            break

        if line.startswith("Relevant Documents:"):
            continue

        documents.append(line)

    return documents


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

lines = extract_westminster_hall_text(html)

debates = parse_debates(lines)

for debate in debates:
    print()
    print("Time:", debate.time)
    print("Motion:", debate.motion)
    print("Mover:", debate.mover)
    print("Relevant Documents:", debate.relevant_documents)
    print("Backbench Business:", debate.backbench_business)