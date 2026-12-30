from docx import Document
from datetime import date

from generate_log import (
    generate_session,
    create_document,
    add_motion,
    main
)

from parse_order_paper import (
    load_order_paper,
    Hyperlink,
    Debate,
    SelectCommitteeStatement
)

from docx.shared import Cm, Pt, RGBColor
import sys
import pytest
from pathlib import Path

def test_thursday_document(tmp_path):
    sitting_date, debates, statements = load_order_paper(
        "samples/orderpaper.html"
    )

    output_path = generate_session(
        sitting_date,
        debates,
        statements=statements,
        output_dir=tmp_path
    )

    assert output_path.exists()

    assert output_path.name == "WH_log_2026-12-10.docx"

    document = Document(output_path)

    text = "\n".join(
        paragraph.text
        for paragraph in document.paragraphs
    )

    assert "Thursday 10 December 2026" in text
    assert "<6B> BACKBENCH BUSINESS" in text
    assert "Josh Newbury x:" in text
    assert "Samantha Niblett x:" in text
    assert "Sitting adjourned." in text

def test_wednesday_morning_document(tmp_path):
    sitting_date, debates, _ = load_order_paper(
        "samples/orderpaper2.html"
    )

    morning_debates = debates[:2]

    output_path = generate_session(
        sitting_date,
        morning_debates,
        session="AM",
        output_dir=tmp_path
    )

    document = Document(output_path)

    text = "\n".join(
        paragraph.text
        for paragraph in document.paragraphs
    )

    assert "Wednesday 18 November 2026" in text

    assert "David Chadwick x:" in text

    assert "Henry Tufnell x:" not in text

    assert "11.30 am" in text
    assert "Sitting suspended." in text
    assert "Sitting adjourned." not in text

    assert output_path.name == "WH_log_2026-11-18_AM.docx"

def test_wednesday_afternoon_document(tmp_path):
    sitting_date, debates, _ = load_order_paper(
        "samples/orderpaper2.html"
    )

    afternoon_debates = debates[2:]

    output_path = generate_session(
        sitting_date,
        afternoon_debates,
        session="PM",
        output_dir=tmp_path
    )

    document = Document(output_path)

    text = "\n".join(
        paragraph.text
        for paragraph in document.paragraphs
    )

    assert "Wednesday 18 November 2026" not in text
    assert "<2> Debate Heading" not in text

    assert text.count("<2c> Debate Heading") == 3

    assert "Andy MacNae x:" in text
    assert "Peter Lamb x:" not in text
    assert "Jess Brown-Fuller x:" in text

    assert "Sitting adjourned." in text

    assert output_path.name == "WH_log_2026-11-18_PM.docx"

def test_thursday_document_formatting(tmp_path):
    sitting_date, debates, statements = load_order_paper(
        "samples/orderpaper.html"
    )

    output_path = generate_session(
        sitting_date,
        debates,
        statements=statements,
        output_dir=tmp_path
    )

    document = Document(output_path)

    section = document.sections[0]

    assert abs(section.page_width.cm - 29.7) < 0.01
    assert abs(section.page_height.cm - 21) < 0.01

    timestamp = next(
        paragraph
        for paragraph in document.paragraphs
        if paragraph.text == "1.30 pm"
    )

    assert timestamp.runs[0].font.size == Pt(12)

    assert timestamp.runs[0].font.color.rgb == RGBColor(
        255, 0, 0
    )

    heading = next(
        paragraph
        for paragraph in document.paragraphs
        if paragraph.text == "<2> Debate Heading"
    )

    assert heading.runs[0].bold is True
    assert heading.runs[0].font.size == Pt(13)

    contribution = next(
        paragraph
        for paragraph in document.paragraphs
        if paragraph.text.startswith("Josh Newbury x:")
    )

    assert contribution.runs[0].bold is True
    assert contribution.runs[-1].text == " "
    assert contribution.runs[-1].bold is False

    relevant_documents = next(
        paragraph
        for paragraph in document.paragraphs
        if paragraph.text.startswith("[Relevant documents:")
    )

    assert (
        relevant_documents.paragraph_format.first_line_indent
        == Cm(1.27)
    )

    for run in relevant_documents.runs:
        assert run.italic is True
        assert run.font.size == Pt(12)

    assert len(relevant_documents.hyperlinks) == 2

    for hyperlink in relevant_documents.hyperlinks:
        for run in hyperlink.runs:
            assert run.italic is True
            assert run.font.size == Pt(12)

def test_hyperlinked_motion(tmp_path):
    document = create_document()

    motion = (
        "That this House has considered e-petitions "
        "738192 and 732559 relating to the sale of fireworks."
    )

    hyperlinks = [
        Hyperlink(
            text="738192",
            url="https://petition.parliament.uk/petitions/738192"
        ),
        Hyperlink(
            text="732559",
            url="https://petition.parliament.uk/petitions/732559"
        )
    ]

    add_motion(document, motion, hyperlinks)

    output_path = tmp_path / "motion_test.docx"

    document.save(output_path)

    document = Document(output_path)

    paragraph = document.paragraphs[0]

    assert paragraph.text == motion

    assert len(paragraph.hyperlinks) == 2

    assert paragraph.hyperlinks[0].text == "738192"
    assert paragraph.hyperlinks[1].text == "732559"

    assert paragraph.hyperlinks[0].url == hyperlinks[0].url
    assert paragraph.hyperlinks[1].url == hyperlinks[1].url

    for run in paragraph.runs:
        assert run.font.size == Pt(10)

    for hyperlink in paragraph.hyperlinks:
        for run in hyperlink.runs:
            assert run.font.size == Pt(10)

    assert paragraph.paragraph_format.first_line_indent == Cm(1.27)

def test_select_committee_statement_document(tmp_path):
    sitting_date = date(2026, 4, 16)

    statement = SelectCommitteeStatement(
        time="1.30pm",
        title="Neuroscience and digital childhoods",
        committee="Science, Innovation and Technology Committee",
        member="Dame Chi Onwurah"
    )

    debates = [
        Debate(
            time="1.50pm",
            motion=(
                "That this House has considered the housing "
                "needs of young people"
            ),
            mover="Susan Murray",
            backbench_business=True
        ),
        Debate(
            time="3.10pm",
            motion=(
                "That this House has considered the NHS "
                "Federated Data Platform"
            ),
            mover="Martin Wrigley",
            backbench_business=True
        )
    ]

    output_path = generate_session(
        sitting_date,
        debates,
        statements=[statement],
        output_dir=tmp_path
    )

    document = Document(output_path)

    text = "\n".join(
        paragraph.text
        for paragraph in document.paragraphs
    )

    assert (
        "<2> Neuroscience and digital childhoods" in text
    )

    assert (
        "<6B> SCIENCE, INNOVATION AND TECHNOLOGY COMMITTEE"
        in text
    )

    assert "[S.UQ/Stat] Dame Chi Onwurah ✓:" in text

    assert text.count("[S.Ans] Dame Chi Onwurah:") == 4

    assert "Susan Murray x:" in text
    assert "Martin Wrigley x:" in text

    assert text.index("Neuroscience and digital childhoods") < (
        text.index("BACKBENCH BUSINESS")
    )

    assert text.index("BACKBENCH BUSINESS") < (
        text.index("That this House has considered the housing")
    )

@pytest.mark.parametrize(
    "session, expected_sessions",
    [
        ("AM", {"AM"}),
        ("PM", {"PM"}),
        ("BOTH", {"AM", "PM"})
    ]
)
def test_session_selection(
    tmp_path,
    monkeypatch,
    session,
    expected_sessions
):
    source = Path("samples/orderpaper2.html").resolve()

    monkeypatch.chdir(tmp_path)

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "generate_log.py",
            str(source),
            "--session",
            session
        ]
    )

    main()

    expected_files = {
        f"WH_log_2026-11-18_{name}.docx"
        for name in expected_sessions
    }

    actual_files = {
        path.name
        for path in Path("output").glob("*.docx")
    }

    assert actual_files == expected_files