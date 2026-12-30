from pathlib import Path
from io import BytesIO
from urllib.parse import urlparse

import requests

from parse_order_paper import (
    load_order_paper as load_html_order_paper
)
from parse_pdf_order_paper import load_pdf_order_paper


def is_pdf_source(source: str) -> bool:
    path = urlparse(source).path.casefold()

    return (
        path.endswith(".pdf")
        or path.rstrip("/").endswith("/pdf")
    )


def load_order_paper(source):
    source = str(source)

    if is_pdf_source(source):

        if source.startswith(("https://", "http://")):
            response = requests.get(source, timeout=30)
            response.raise_for_status()

            if not response.content.startswith(b"%PDF-"):
                raise ValueError("Downloaded content is not a PDF.")

            with BytesIO(response.content) as pdf_file:
                return load_pdf_order_paper(pdf_file)

        return load_pdf_order_paper(Path(source))

    return load_html_order_paper(source)