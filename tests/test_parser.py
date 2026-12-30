from datetime import date

from parse_order_paper import (
    load_order_paper,
    parse_business,
    OrderPaperParagraph,
    Hyperlink
)


def test_thursday_order_paper():
    sitting_date, debates, statements = load_order_paper(
        "samples/orderpaper.html"
    )

    assert sitting_date == date(2026, 12, 10)
    assert len(debates) == 2
    assert len(statements) == 0

    assert debates[0].time == "1.30pm"
    assert debates[0].mover == "Josh Newbury"
    assert debates[0].backbench_business is True

    assert debates[1].time == "3.00pm"
    assert debates[1].mover == "Samantha Niblett"
    assert debates[1].backbench_business is True


def test_thursday_relevant_documents():
    _, debates, _ = load_order_paper(
        "samples/orderpaper.html"
    )

    assert len(debates[0].relevant_documents) == 0

    documents = debates[1].relevant_documents

    assert len(documents) == 1

    hyperlinks = documents[0].hyperlinks

    assert len(hyperlinks) == 2

    assert hyperlinks[0].text == "HC 430"
    assert hyperlinks[1].text == "HC 1350"

    assert hyperlinks[0].url == (
        "https://committees.parliament.uk/"
        "publications/48718/standard/pdf/"
    )

    assert hyperlinks[1].url == (
        "https://committees.parliament.uk/"
        "publications/49799/standard/pdf/"
    )

def test_wednesday_order_paper():
    sitting_date, debates, statements = load_order_paper(
        "samples/orderpaper2.html"
    )

    assert sitting_date == date(2026, 11, 18)
    assert len(debates) == 5
    assert len(statements) == 0

    assert [debate.time for debate in debates] == [
        "9.30am",
        "11.00am",
        "2.30pm",
        "4.00pm",
        "4.30pm"
    ]

    assert [debate.mover for debate in debates] == [
        "David Chadwick",
        "Henry Tufnell",
        "Andy MacNae",
        "Peter Lamb",
        "Jess Brown-Fuller"
    ]

    assert not any(
        debate.backbench_business for debate in debates
    )

def test_select_committee_statement():
    lines = [
        "1.30pm",
        (
            "Select Committee Statement on the Science, "
            "Innovation and Technology Committee’s inquiry "
            "on Neuroscience and digital childhoods: "
            "Dame Chi Onwurah"
        ),
        "1.50pm",
        (
            "That this House has considered the housing "
            "needs of young people: Susan Murray"
        ),
        "3.10pm",
        (
            "That this House has considered the NHS "
            "Federated Data Platform: Martin Wrigley"
        ),
        "Notes:",
        (
            "The subjects for these debates were determined "
            "by the Backbench Business Committee. "
            "The sitting will be suspended and time added "
            "if divisions take place in the main Chamber."
        )
    ]

    paragraphs = [
        OrderPaperParagraph(text=line)
        for line in lines
    ]

    debates, statements = parse_business(paragraphs)

    assert len(statements) == 1
    assert len(debates) == 2

    statement = statements[0]

    assert statement.time == "1.30pm"
    assert statement.member == "Dame Chi Onwurah"
    assert statement.title == "Neuroscience and digital childhoods"

    assert statement.committee == (
        "Science, Innovation and Technology Committee"
    )

    assert all(debate.backbench_business for debate in debates)

def test_multiple_petition_links():
    paragraphs = [
        OrderPaperParagraph(text="4.30pm"),
        OrderPaperParagraph(
            text=(
                "That this House has considered e-petitions "
                "738192 and 732559 relating to the sale of "
                "fireworks: Robbie Moore"
            ),
            hyperlinks=[
                Hyperlink(
                    text="738192",
                    url="https://petition.parliament.uk/petitions/738192"
                ),
                Hyperlink(
                    text="732559",
                    url="https://petition.parliament.uk/petitions/732559"
                )
            ]
        )
    ]

    debates, statements = parse_business(paragraphs)

    assert len(debates) == 1
    assert len(statements) == 0

    debate = debates[0]

    assert debate.mover == "Robbie Moore"
    assert len(debate.motion_links) == 2

    assert debate.motion_links[0].text == "738192"
    assert debate.motion_links[1].text == "732559"

    assert debate.motion_links[0].url == (
        "https://petition.parliament.uk/petitions/738192"
    )

    assert debate.motion_links[1].url == (
        "https://petition.parliament.uk/petitions/732559"
    )