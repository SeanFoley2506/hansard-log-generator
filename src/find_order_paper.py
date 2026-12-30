import argparse

from datetime import date
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from parse_order_paper import fetch_html


BASE_URL = "https://commonsbusiness.parliament.uk"


def extract_order_paper_url(html, page_url):
    soup = BeautifulSoup(html, "html.parser")

    links = soup.find_all("a", href=True)

    for link in links:
        if link.get_text(" ", strip=True) == "View Order Paper HTML file":
            return urljoin(page_url, link["href"])

    for link in links:
        if link.get_text(" ", strip=True) == "View Order Paper PDF file":
            return urljoin(page_url, link["href"])

    raise ValueError(
        "No Order Paper link was found on the selected date's page."
    )


def find_order_paper_url(sitting_date):
    page_url = f"{BASE_URL}/{sitting_date.isoformat()}"

    html = fetch_html(page_url)

    return extract_order_paper_url(html, page_url)


def main():
    parser = argparse.ArgumentParser(
        description="Find a Commons Order Paper by date."
    )

    parser.add_argument(
        "date",
        type=date.fromisoformat,
        help="Sitting date in YYYY-MM-DD format"
    )

    args = parser.parse_args()

    url = find_order_paper_url(args.date)

    print("Order Paper URL:", url)


if __name__ == "__main__":
    main()