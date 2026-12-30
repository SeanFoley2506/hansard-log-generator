from datetime import date

import pytest
import parse_pdf_order_paper

from order_paper_loader import load_order_paper


@pytest.fixture
def member_reference(monkeypatch):
    names = {
        "dr roz savage": "Dr Roz Savage",
        "david chadwick": "David Chadwick",
        "henry tufnell": "Henry Tufnell",
        "andy macnae": "Andy MacNae",
        "peter lamb": "Peter Lamb",
        "jess brown-fuller": "Jess Brown-Fuller"
    }

    monkeypatch.setattr(
        parse_pdf_order_paper,
        "load_member_names",
        lambda: names
    )


def test_pdf_only_order_paper(member_reference):
    sitting_date, debates, statements = load_order_paper(
        "samples/orderpaper_pdf_only.pdf"
    )

    assert sitting_date == date(2026, 11, 16)
    assert len(debates) == 1
    assert len(statements) == 0

    debate = debates[0]

    assert debate.time == "4.30pm"
    assert debate.mover == (
        "Dr Roz Savage, on behalf of the Petitions Committee"
    )
    assert len(debate.motion_links) == 1
    assert debate.motion_links[0].url == (
        "https://petition.parliament.uk/petitions/767687"
    )
    assert len(debate.relevant_documents) == 2
    assert debate.relevant_documents[0].hyperlinks[0].text == "HC 713"
    assert debate.relevant_documents[1].hyperlinks[0].text == "HC 1317"
    assert debate.backbench_business is False


def test_pdf_matches_html(member_reference):
    html_date, html_debates, html_statements = load_order_paper(
        "samples/orderpaper2.html"
    )

    pdf_date, pdf_debates, pdf_statements = load_order_paper(
        "samples/orderpaper2.pdf"
    )

    assert pdf_date == html_date
    assert len(pdf_debates) == len(html_debates) == 5
    assert pdf_statements == html_statements == []

    for html_debate, pdf_debate in zip(html_debates, pdf_debates):
        assert pdf_debate.time == html_debate.time
        assert pdf_debate.motion == html_debate.motion
        assert pdf_debate.mover == html_debate.mover

        assert (
            pdf_debate.backbench_business
            == html_debate.backbench_business
        )

        assert [
            document.text
            for document in pdf_debate.relevant_documents
        ] == [
            document.text
            for document in html_debate.relevant_documents
        ]