from datetime import date, datetime, timedelta
from pathlib import Path

from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_ALIGN_PARAGRAPH

from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.text.run import Run

from parse_order_paper import Hyperlink, OrderPaperParagraph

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


def add_debate_heading(document, first_debate=True):
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

    if first_debate:
        heading = "<2> Debate Heading"
    else:
        heading = "<2c> Debate Heading"

    run = paragraph.add_run(heading)
    run.font.size = DEBATE_HEADING_SIZE

def add_relevant_documents(document, relevant_documents):
    if not relevant_documents:
        return

    paragraph = document.add_paragraph()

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
    count=DEFAULT_MEMBER_PLACEHOLDERS
):
    for _ in range(count):
        add_contribution_placeholder(document, "Member ✓:")

    add_contribution_placeholder(document, "Minister ✓:")

    add_contribution_placeholder(document, "Member x:")

# End of debate

def add_decision(document, motion, hyperlinks=()):
    document.add_paragraph()

    paragraph = document.add_paragraph()
    run = paragraph.add_run("Decision:")
    run.font.size = BODY_SIZE
    run.bold = True

    paragraph = document.add_paragraph()
    paragraph.paragraph_format.left_indent = Cm(1.27)

    run = paragraph.add_run("Question put and agreed to.")
    run.font.size = BODY_SIZE

    paragraph = document.add_paragraph()
    paragraph.paragraph_format.first_line_indent = Cm(1.27)

    run = paragraph.add_run("Resolved,")
    run.font.size = BODY_SIZE

    add_motion(document, motion, hyperlinks)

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


def main():
    document = create_document()

    sitting_date = date(2026, 1, 19)
    debate_time = "4.30pm"
    mover = "Robbie Moore"

    motion = (
        "That this House has considered e-petitions "
        "738192 and 732559 relating to the sale of fireworks."
    )

    motion_links = [
        Hyperlink(
            text="738192",
            url="https://petition.parliament.uk/petitions/738192"
        ),
        Hyperlink(
            text="732559",
            url="https://petition.parliament.uk/petitions/732559"
        )
    ]

    add_sitting_heading(document, sitting_date)

    add_debate_heading(document)

    relevant_documents = [
        OrderPaperParagraph(
            text=(
                "First Report the Education Committee, Growing up in "
                "the online world: The Education Committee’s response "
                "to the Government’s consultation, HC187, "
                "and the Government’s response, HC644"
            ),
            hyperlinks=[
                Hyperlink(
                    text="HC187",
                    url="https://committees.parliament.uk/publications/53168/standard/pdf/"
                ),
                Hyperlink(
                    text="HC644",
                    url="https://committees.parliament.uk/publications/54893/standard/pdf/"
                )
            ]
        ),
        OrderPaperParagraph(
            text=(
                "Correspondence from the Education Committee to the "
                "Secretaries of State for Education and Science, "
                "Innovation and Technology, on Growing up in the "
                "online world: follow-up evidence from Meta, Roblox "
                "and TikTok, reported to the House on 16 June 2026"
            ),
            hyperlinks=[
                Hyperlink(
                    text="16 June 2026",
                    url="https://committees.parliament.uk/publications/53658/standard/pdf/"
                )
            ]
        )
    ]

    add_relevant_documents(document, relevant_documents)

    add_recording_checklist(document)

    add_timestamp(document, format_hansard_time(debate_time))

    add_chair_intro(document)

    add_optional_timestamp(document, debate_time)

    add_mover(document, mover)

    add_motion(document, motion, motion_links)

    add_opening_speech(document)

    add_contribution_placeholders(document)

    add_decision(document, motion, motion_links)

    add_end_of_sitting(document)

    output_path = Path("output/debate_test.docx")
    document.save(output_path)

    print("Document saved:", output_path)

if __name__ == "__main__":
    main()