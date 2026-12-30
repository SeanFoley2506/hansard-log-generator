from datetime import date, datetime, timedelta
from pathlib import Path
import argparse

import re
from find_order_paper import find_order_paper_url

from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_ALIGN_PARAGRAPH

from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.text.run import Run

from order_paper_loader import load_order_paper

TIMESTAMP_RED = RGBColor(255, 0, 0)
INSTRUCTION_GREEN = RGBColor(83, 129, 53)

BODY_SIZE = Pt(12)
MOTION_SIZE = Pt(10)
DEBATE_HEADING_SIZE = Pt(13)

DEFAULT_MEMBER_PLACEHOLDERS = 4

# Hyperlink stuff

def add_hyperlink(paragraph, text, url, size, italic=False):
    relationship_id = paragraph.part.relate_to(
        url,
        RT.HYPERLINK,
        is_external=True
    )

    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), relationship_id)

    run_element = OxmlElement("w:r")
    hyperlink.append(run_element)

    run = Run(run_element, paragraph)
    run.text = text
    run.font.size = size
    run.font.color.rgb = RGBColor(0, 0, 255)
    run.underline = True
    run.italic = italic

    paragraph._p.append(hyperlink)

def add_linked_text(paragraph, text, hyperlinks, size, italic=False):
    cursor = 0

    for hyperlink in hyperlinks:
        start = text.find(hyperlink.text, cursor)

        if start == -1:
            print("Warning: hyperlink text not found:", hyperlink.text)
            continue

        before_link = text[cursor:start]

        if before_link:
            run = paragraph.add_run(before_link)
            run.font.size = size
            run.italic = italic

        add_hyperlink(
            paragraph,
            hyperlink.text,
            hyperlink.url,
            size,
            italic
        )

        cursor = start + len(hyperlink.text)

    remaining_text = text[cursor:]

    if remaining_text:
        run = paragraph.add_run(remaining_text)
        run.font.size = size
        run.italic = italic

# Beginning of document generation

def create_document():
    document = Document()

    section = document.sections[0]

    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width = Cm(29.7)
    section.page_height = Cm(21)

    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(2.54)
    section.right_margin = Cm(2.54)

    normal = document.styles["Normal"]

    normal.font.name = "Calibri"
    normal.font.size = Pt(11)

    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(8)
    normal.paragraph_format.line_spacing = 259 / 240

    return document


def add_sitting_heading(document, sitting_date):
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

    run = paragraph.add_run("Westminster Hall")
    run.font.size = Pt(16)
    run.bold = True

    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

    formatted_date = (
        f"{sitting_date:%A} "
        f"{sitting_date.day} "
        f"{sitting_date:%B %Y}"
    )

    run = paragraph.add_run(formatted_date)
    run.font.size = Pt(12)
    run.italic = True

    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

    run = paragraph.add_run("[ _________ ")
    run.font.size = Pt(12)

    run = paragraph.add_run("in the Chair")
    run.font.size = Pt(12)
    run.italic = True

    run = paragraph.add_run("]")
    run.font.size = Pt(12)

def add_backbench_business_heading(document):
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

    run = paragraph.add_run("<6B> BACKBENCH BUSINESS")
    run.font.size = DEBATE_HEADING_SIZE
    run.bold = True

def add_debate_heading(
    document,
    first_debate=True,
    title="Debate Heading"
):
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

    if first_debate:
        heading = f"<2> {title}"
    else:
        heading = f"<2c> {title}"

    run = paragraph.add_run(heading)
    run.font.size = DEBATE_HEADING_SIZE
    run.bold = True

def add_relevant_documents(document, relevant_documents):
    if not relevant_documents:
        return

    paragraph = document.add_paragraph()
    paragraph.paragraph_format.first_line_indent = Cm(1.27)

    run = paragraph.add_run("[Relevant documents: ")
    run.font.size = BODY_SIZE
    run.italic = True

    for index, relevant_document in enumerate(relevant_documents):
        text = relevant_document.text.strip().removesuffix(".")

        add_linked_text(
            paragraph,
            text,
            relevant_document.hyperlinks,
            BODY_SIZE,
            italic=True
        )

        if index < len(relevant_documents) - 1:
            if index == len(relevant_documents) - 2:
                separator = "; and "
            else:
                separator = "; "

            run = paragraph.add_run(separator)
            run.font.size = BODY_SIZE
            run.italic = True

    run = paragraph.add_run(".]")
    run.font.size = BODY_SIZE
    run.italic = True

def add_recording_checklist(document):
    paragraph = document.add_paragraph()

    run = paragraph.add_run(
        "[CHECKNOTE (please tick both): "
        "a) is the Zoom recorder running?\t\t"
        "b) Is the sound recording on "
        "(red light on speaker’s mic)?\t]"
    )

    run.bold = True
    run.font.size = BODY_SIZE
    run.font.color.rgb = INSTRUCTION_GREEN

def add_chair_intro(document):
    paragraph = document.add_paragraph()

    run = paragraph.add_run("_______ (in the Chair):")
    run.bold = True
    run.font.size = BODY_SIZE

    run = paragraph.add_run(" I remind hon. Members...")
    run.font.size = BODY_SIZE

# All the timestamp stuff

def add_timestamp(document, time):
    paragraph = document.add_paragraph()

    run = paragraph.add_run(time)
    run.font.size = BODY_SIZE
    run.font.color.rgb = TIMESTAMP_RED

def format_hansard_time(order_paper_time, minutes_to_add=0):
    parsed_time = datetime.strptime(order_paper_time, "%I.%M%p")

    adjusted_time = parsed_time + timedelta(minutes=minutes_to_add)

    hour = int(adjusted_time.strftime("%I"))
    minute = adjusted_time.minute
    period = adjusted_time.strftime("%p").lower()

    if minute == 0:
        return f"{hour} {period}"

    return f"{hour}.{minute} {period}"

def add_optional_timestamp(document, order_paper_time):
    paragraph = document.add_paragraph()

    adjusted_time = format_hansard_time(
        order_paper_time,
        minutes_to_add=1
    )

    run = paragraph.add_run(adjusted_time + " ")
    run.font.size = BODY_SIZE
    run.font.color.rgb = TIMESTAMP_RED

    run = paragraph.add_run(
        "[If the Chair’s introductory comments last more than a minute]"
    )

    run.font.size = BODY_SIZE
    run.font.color.rgb = INSTRUCTION_GREEN


# Speech stuff

def add_mover(document, mover):
    paragraph = document.add_paragraph()

    run = paragraph.add_run(mover)
    run.bold = True
    run.font.size = BODY_SIZE

    run = paragraph.add_run(" ✓: I beg to move,")
    run.font.size = BODY_SIZE

def add_motion(document, motion, hyperlinks=()):
    paragraph = document.add_paragraph()

    paragraph.paragraph_format.first_line_indent = Cm(1.27)

    add_linked_text(
        paragraph,
        motion,
        hyperlinks,
        MOTION_SIZE
    )

def add_opening_speech(document):
    paragraph = document.add_paragraph()

    paragraph.paragraph_format.first_line_indent = Cm(1.27)

    run = paragraph.add_run("It is a pleasure...")
    run.font.size = BODY_SIZE
    run.bold = False
    run.italic = False

# Placeholder stuff

def add_contribution_placeholder(document, attribution):
    document.add_paragraph()

    add_timestamp(document, "Time")

    paragraph = document.add_paragraph()

    run = paragraph.add_run(attribution)
    run.font.size = BODY_SIZE
    run.bold = True

    run = paragraph.add_run(" ")
    run.font.size = BODY_SIZE
    run.bold = False

def add_contribution_placeholders(
    document,
    mover,
    count=DEFAULT_MEMBER_PLACEHOLDERS,
    include_wind_up=True
):
    for _ in range(count):
        add_contribution_placeholder(document, "Member ✓:")

    add_contribution_placeholder(document, "Minister ✓:")

    if include_wind_up:
        add_contribution_placeholder(document, f"{mover} x:")

# End of debate

def add_decision(
    document,
    motion,
    hyperlinks=(),
    short_debate=False
):
    document.add_paragraph()

    paragraph = document.add_paragraph()
    run = paragraph.add_run("Decision:")
    run.font.size = BODY_SIZE
    run.bold = True

    if short_debate:
        run = paragraph.add_run(
            " [Add 'Resolved,' and repeat the motion only "
            "if the debate lasts more than 30 minutes.]"
        )
        run.font.size = BODY_SIZE
        run.font.color.rgb = INSTRUCTION_GREEN
        run.bold = False

    paragraph = document.add_paragraph()
    paragraph.paragraph_format.left_indent = Cm(1.27)

    run = paragraph.add_run("Question put and agreed to.")
    run.font.size = BODY_SIZE

    if not short_debate:
        paragraph = document.add_paragraph()
        paragraph.paragraph_format.first_line_indent = Cm(1.27)

        run = paragraph.add_run("Resolved,")
        run.font.size = BODY_SIZE

        add_motion(document, motion, hyperlinks)

def add_inter_debate_procedure(document):
    document.add_paragraph()

    paragraph = document.add_paragraph()
    run = paragraph.add_run(
        "Just in case (if suspension three minutes or more?)"
    )
    run.font.size = BODY_SIZE
    run.font.color.rgb = INSTRUCTION_GREEN

    add_timestamp(document, "Time")

    paragraph = document.add_paragraph()
    paragraph.paragraph_format.left_indent = Cm(1.27)

    run = paragraph.add_run("Sitting suspended.")
    run.font.size = BODY_SIZE
    run.italic = True

    paragraph = document.add_paragraph()
    run = paragraph.add_run("Or")
    run.font.size = BODY_SIZE
    run.font.color.rgb = INSTRUCTION_GREEN

    paragraph = document.add_paragraph()
    paragraph.paragraph_format.left_indent = Cm(1.27)

    run = paragraph.add_run(
        "Motion lapsed (Standing Order No. 10(6))."
    )
    run.font.size = BODY_SIZE
    run.italic = True

    document.add_paragraph()

def add_change_of_chair(document, optional=True):
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

    run = paragraph.add_run("[_________ ")
    run.font.size = BODY_SIZE

    run = paragraph.add_run("in the Chair")
    run.font.size = BODY_SIZE
    run.italic = True

    run = paragraph.add_run("]")
    run.font.size = BODY_SIZE

    if optional:
        run = paragraph.add_run(
            " [delete if not a change of Chair]"
        )
        run.font.size = BODY_SIZE
        run.font.color.rgb = INSTRUCTION_GREEN

def add_end_of_morning(document):
    add_timestamp(document, "Time")

    paragraph = document.add_paragraph()
    paragraph.paragraph_format.left_indent = Cm(1.27)

    run = paragraph.add_run("Sitting suspended.")
    run.font.size = BODY_SIZE
    run.italic = True

    paragraph = document.add_paragraph()
    run = paragraph.add_run("Or")
    run.font.size = BODY_SIZE
    run.font.color.rgb = INSTRUCTION_GREEN

    paragraph = document.add_paragraph()
    paragraph.paragraph_format.left_indent = Cm(1.27)

    run = paragraph.add_run(
        "Motion lapsed (Standing Order No. 10(6))."
    )
    run.font.size = BODY_SIZE
    run.italic = True

    add_timestamp(document, "11.30 am")

    paragraph = document.add_paragraph()
    paragraph.paragraph_format.left_indent = Cm(1.27)

    run = paragraph.add_run("Sitting suspended.")
    run.font.size = BODY_SIZE
    run.italic = True

def add_end_of_sitting(document):
    add_timestamp(document, "Time")

    paragraph = document.add_paragraph()
    paragraph.paragraph_format.left_indent = Cm(1.27)

    run = paragraph.add_run("Sitting adjourned.")
    run.font.size = BODY_SIZE
    run.italic = True

    paragraph = document.add_paragraph()
    run = paragraph.add_run("Or")
    run.font.size = BODY_SIZE
    run.font.color.rgb = INSTRUCTION_GREEN

    document.add_paragraph()

    add_timestamp(document, "Time")

    paragraph = document.add_paragraph()
    paragraph.paragraph_format.left_indent = Cm(1.27)

    run = paragraph.add_run(
        "Motion lapsed, and sitting adjourned without "
        "Question put (Standing Order No. 10(14))."
    )
    run.font.size = BODY_SIZE
    run.italic = True

def add_select_committee_statement(document, statement):
    add_debate_heading(document, title=statement.title)

    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

    run = paragraph.add_run(
        f"<6B> {statement.committee.upper()}"
    )
    run.font.size = DEBATE_HEADING_SIZE
    run.bold = True

    paragraph = document.add_paragraph()
    paragraph.paragraph_format.left_indent = Cm(1.27)

    run = paragraph.add_run("Select Committee statement")
    run.font.size = BODY_SIZE
    run.italic = True

    add_relevant_documents(
        document,
        statement.relevant_documents
    )

    add_recording_checklist(document)

    add_timestamp(
        document,
        format_hansard_time(statement.time)
    )

    paragraph = document.add_paragraph()

    run = paragraph.add_run("_______ (in the Chair):")
    run.font.size = BODY_SIZE
    run.bold = True

    run = paragraph.add_run(
        " We begin with the Select Committee statement"
    )
    run.font.size = BODY_SIZE

    paragraph = document.add_paragraph()

    run = paragraph.add_run(
        "[use Qn mode in set-ups, leave S.SQ/S.Ans on log "
        "with name to guide reporter]"
    )
    run.font.size = BODY_SIZE
    run.font.color.rgb = INSTRUCTION_GREEN

    add_optional_timestamp(document, statement.time)

    paragraph = document.add_paragraph()

    run = paragraph.add_run(
        f"[S.UQ/Stat] {statement.member} ✓:"
    )
    run.font.size = BODY_SIZE
    run.bold = True

    run = paragraph.add_run(" Thank you...")
    run.font.size = BODY_SIZE
    run.bold = False

    for _ in range(4):
        document.add_paragraph()

        for attribution in (
            "[S.SQ] Member ✓:",
            f"[S.Ans] {statement.member}:"
        ):
            paragraph = document.add_paragraph()

            run = paragraph.add_run(attribution)
            run.font.size = BODY_SIZE
            run.bold = True

            run = paragraph.add_run(" ")
            run.font.size = BODY_SIZE
            run.bold = False

    document.add_paragraph()

    paragraph = document.add_paragraph()

    run = paragraph.add_run(
        "Just runs out of time, no procedure, but in case "
        "goes short (if suspension three minutes or more?)..."
    )
    run.font.size = BODY_SIZE
    run.font.color.rgb = INSTRUCTION_GREEN

    add_timestamp(document, "Time")

    paragraph = document.add_paragraph()
    paragraph.paragraph_format.left_indent = Cm(1.27)

    run = paragraph.add_run("Sitting suspended.")
    run.font.size = BODY_SIZE
    run.italic = True

    document.add_paragraph()


def generate_session(
    sitting_date,
    debates,
    session="full",
    statements=(),
    output_dir="output"
):
    document = create_document()

    if session != "PM":
        add_sitting_heading(document, sitting_date)

    for statement in statements:
        add_select_committee_statement(document, statement)

    if sitting_date.weekday() == 3:
        if all(debate.backbench_business for debate in debates):
            add_backbench_business_heading(document)

    for index, debate in enumerate(debates):
        mover = debate.mover.removesuffix(
            ", on behalf of the Petitions Committee"
        )

        motion = debate.motion.strip()

        if not motion.endswith("."):
            motion += "."

        scheduled_time = datetime.strptime(
            debate.time,
            "%I.%M%p"
        )

        short_debate = (
            sitting_date.weekday() in (1, 2)
            and scheduled_time.hour in (11, 16)
            and scheduled_time.minute == 0
        )

        add_debate_heading(
            document,
            first_debate=(index == 0 and session != "PM")
        )

        if index == 0 and session == "PM":
            add_change_of_chair(document, optional=False)

        elif index > 0:
            add_change_of_chair(document)

        add_relevant_documents(
            document,
            debate.relevant_documents
        )

        add_recording_checklist(document)

        add_timestamp(
            document,
            format_hansard_time(debate.time)
        )

        add_chair_intro(document)

        add_optional_timestamp(document, debate.time)

        add_mover(document, mover)

        add_motion(document, motion, debate.motion_links)

        add_opening_speech(document)

        if short_debate:
            add_contribution_placeholders(
                document,
                mover,
                count=1,
                include_wind_up=False
            )
        else:
            add_contribution_placeholders(document, mover)

        add_decision(
            document,
            motion,
            debate.motion_links,
            short_debate=short_debate
        )

        if index < len(debates) - 1:
            add_inter_debate_procedure(document)

        elif session == "AM":
            add_end_of_morning(document)

        else:
            add_end_of_sitting(document)

    filename = f"WH_log_{sitting_date.isoformat()}"

    if session != "full":
        filename += f"_{session}"

    output_folder = Path(output_dir)
    output_folder.mkdir(parents=True, exist_ok=True)

    output_path = output_folder / f"{filename}.docx"

    document.save(output_path)

    print("Document saved:", output_path)

    return output_path


def main():
    parser = argparse.ArgumentParser(
        description="Generate Hansard Westminster Hall logs."
    )

    parser.add_argument(
        "source",
        help="Sitting date (YYYY-MM-DD), Order Paper URL or local HTML file"
    )

    parser.add_argument(
        "--session",
        type=str.upper,
        choices=["AM", "PM", "BOTH"],
        default="BOTH",
        help="Which sitting to generate"
    )

    args = parser.parse_args()

    source = args.source

    requested_date = None

    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", source):
        try:
            requested_date = date.fromisoformat(source)
            source = find_order_paper_url(requested_date)

        except ValueError as error:
            raise SystemExit(str(error)) from None

    sitting_date, debates, statements = load_order_paper(source)

    if requested_date is not None and sitting_date != requested_date:
        raise SystemExit(
            f"Requested Order Paper for {requested_date}, "
            f"but received Order Paper for {sitting_date}."
        )

    if statements:
        if sitting_date.weekday() != 3 or len(statements) != 1:
            raise SystemExit(
                "Only Thursday sittings with one Select Committee "
                "statement are currently supported."
            )

        if not debates or datetime.strptime(
            statements[0].time, "%I.%M%p"
        ) >= datetime.strptime(debates[0].time, "%I.%M%p"):
            raise SystemExit(
                "Expected a Select Committee statement "
                "before the first debate."
            )

    if not debates:
        raise SystemExit("No Westminster Hall debates found.")

    weekday = sitting_date.weekday()

    if weekday in (0, 3):
        if args.session != "BOTH":
            parser.error(
                "Monday and Thursday sittings have a single log."
            )

        generate_session(
            sitting_date,
            debates,
            statements=statements
        )

    elif weekday in (1, 2):
        morning_debates = []
        afternoon_debates = []

        for debate in debates:
            scheduled_time = datetime.strptime(
                debate.time,
                "%I.%M%p"
            )

            if scheduled_time.hour < 12:
                morning_debates.append(debate)
            else:
                afternoon_debates.append(debate)

        if args.session in ("AM", "BOTH"):
            if morning_debates:
                generate_session(
                    sitting_date,
                    morning_debates,
                    session="AM"
                )
            else:
                print("No morning debates found.")

        if args.session in ("PM", "BOTH"):
            if afternoon_debates:
                generate_session(
                    sitting_date,
                    afternoon_debates,
                    session="PM"
                )
            else:
                print("No afternoon debates found.")

    else:
        raise SystemExit(
            "Currently, this generator supports "
            "Monday to Thursday sittings only."
        )

if __name__ == "__main__":
    main()