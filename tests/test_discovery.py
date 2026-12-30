import sys
import pytest

from datetime import date
from pathlib import Path

import find_order_paper
import generate_log

from find_order_paper import extract_order_paper_url

import order_paper_loader
from types import SimpleNamespace

def test_extract_order_paper_url():
    html = """
    <a href="Document/109534/Html?subType=Standard">
        View Votes and Proceedings HTML file
    </a>

    <a href="Document/109765/Html?subType=Standard">
        View Order Paper HTML file
    </a>
    """

    page_url = "https://commonsbusiness.parliament.uk/2026-12-14"

    result = extract_order_paper_url(html, page_url)

    assert result == (
        "https://commonsbusiness.parliament.uk/"
        "Document/109765/Html?subType=Standard"
    )

def test_pdf_only_order_paper():
    html = """
    <a href="Document/108609/Pdf?subType=Standard">
        View Order Paper PDF file
    </a>
    """

    result = extract_order_paper_url(
        html,
        "https://commonsbusiness.parliament.uk/2026-11-16"
    )

    assert result == (
        "https://commonsbusiness.parliament.uk/"
        "Document/108609/Pdf?subType=Standard"
    )


def test_no_order_paper():
    html = "<p>No business papers available.</p>"

    with pytest.raises(ValueError, match="No Order Paper"):
        extract_order_paper_url(
            html,
            "https://commonsbusiness.parliament.uk/2026-12-25"
        )

def test_find_order_paper_by_date(monkeypatch):
    def fake_fetch_html(url):
        assert url == (
            "https://commonsbusiness.parliament.uk/2026-12-14"
        )

        return """
        <a href="Document/109765/Html?subType=Standard">
            View Order Paper HTML file
        </a>
        """

    monkeypatch.setattr(
        find_order_paper,
        "fetch_html",
        fake_fetch_html
    )

    result = find_order_paper.find_order_paper_url(
        date(2026, 12, 14)
    )

    assert result == (
        "https://commonsbusiness.parliament.uk/"
        "Document/109765/Html?subType=Standard"
    )

def test_wrong_order_paper_date(tmp_path, monkeypatch):
    source = Path("samples/orderpaper.html").resolve()

    def fake_discovery(sitting_date):
        return str(source)

    monkeypatch.setattr(
        generate_log,
        "find_order_paper_url",
        fake_discovery
    )

    monkeypatch.chdir(tmp_path)

    monkeypatch.setattr(
        sys,
        "argv",
        ["generate_log.py", "2026-12-14"]
    )

    with pytest.raises(SystemExit, match="Requested Order Paper"):
        generate_log.main()

    assert not Path("output").exists()

def test_generate_log_by_date(tmp_path, monkeypatch):
    source = Path("samples/orderpaper2.html").resolve()

    def fake_discovery(sitting_date):
        assert sitting_date == date(2026, 11, 18)
        return str(source)

    monkeypatch.setattr(
        generate_log,
        "find_order_paper_url",
        fake_discovery
    )

    monkeypatch.chdir(tmp_path)

    monkeypatch.setattr(
        sys,
        "argv",
        ["generate_log.py", "2026-11-18", "--session", "PM"]
    )

    generate_log.main()

    assert Path("output/WH_log_2026-11-18_PM.docx").exists()

    assert not Path("output/WH_log_2026-11-18_AM.docx").exists()

def test_html_preferred_over_pdf():
    html = """
    <a href="Document/109765/Pdf?subType=Standard">
        View Order Paper PDF file
    </a>

    <a href="Document/109765/Html?subType=Standard">
        View Order Paper HTML file
    </a>
    """

    result = extract_order_paper_url(
        html,
        "https://commonsbusiness.parliament.uk/2026-12-14"
    )

    assert result == (
        "https://commonsbusiness.parliament.uk/"
        "Document/109765/Html?subType=Standard"
    )

def test_generate_log_from_pdf_by_date(tmp_path, monkeypatch):
    pdf_content = Path(
        "samples/orderpaper_pdf_only.pdf"
    ).read_bytes()

    def fake_fetch_html(url):
        assert url == (
            "https://commonsbusiness.parliament.uk/2026-11-16"
        )

        return """
        <a href="Document/108609/Pdf?subType=Standard">
            View Order Paper PDF file
        </a>
        """

    def fake_download(url, timeout):
        assert url == (
            "https://commonsbusiness.parliament.uk/"
            "Document/108609/Pdf?subType=Standard"
        )

        return SimpleNamespace(
            content=pdf_content,
            raise_for_status=lambda: None
        )

    monkeypatch.setattr(
        find_order_paper,
        "fetch_html",
        fake_fetch_html
    )

    monkeypatch.setattr(
        order_paper_loader.requests,
        "get",
        fake_download
    )

    monkeypatch.chdir(tmp_path)

    monkeypatch.setattr(
        sys,
        "argv",
        ["generate_log.py", "2026-11-16"]
    )

    generate_log.main()

    logs = list(Path("output").glob("*2026-11-16*.docx"))

    assert len(logs) == 1