from docx import Document
from pathlib import Path
from lxml import etree

def main():
    template_path = Path("templates/01 WH log template Mon.docx")
    document = Document(template_path)

    for index, section in enumerate(document.sections):
        print("Section:", index)
        print("Page width:", section.page_width.cm)
        print("Page height:", section.page_height.cm)
        print("Top margin:", section.top_margin.cm)
        print("Bottom margin:", section.bottom_margin.cm)
        print("Left margin:", section.left_margin.cm)
        print("Right margin:", section.right_margin.cm)

    normal_style = document.styles["Normal"]

    print()
    print("Normal style:")
    print("Font:", normal_style.font.name)
    print("Font size:", normal_style.font.size)
    print("Paragraph spacing before:", normal_style.paragraph_format.space_before)
    print("Paragraph spacing after:", normal_style.paragraph_format.space_after)
    print("Line spacing:", normal_style.paragraph_format.line_spacing)

    for index in [0, 1, 2, 3, 4, 5, 8, 9, 10, 13, 14, 38, 39, 40, 41]:
        paragraph = document.paragraphs[index]
        formatting = paragraph.paragraph_format

        print()
        print("Paragraph:", index)
        print("Text:", repr(paragraph.text))
        print("Style:", paragraph.style.name)
        print("Alignment:", paragraph.alignment)
        print("Left indent:", formatting.left_indent)
        print("Right indent:", formatting.right_indent)
        print("First line indent:", formatting.first_line_indent)
        print("Space before:", formatting.space_before)
        print("Space after:", formatting.space_after)
        print("Line spacing:", formatting.line_spacing)

    print()
    print("DOCUMENT DEFAULTS")

    defaults = document.styles.element.xpath("./w:docDefaults")

    for element in defaults:
        print(etree.tostring(element, pretty_print=True, encoding="unicode"))

    for index in [0, 2, 3, 4]:
        paragraph = document.paragraphs[index]

        print()
        print("Paragraph:", index)

        for run in paragraph.runs:
            print(
                repr(run.text),
                "Bold:", run.bold,
                "Italic:", run.italic,
                "Font:", run.font.name,
                "Size:", run.font.size.pt if run.font.size else None,
                "Colour:", run.font.color.rgb
            )
if __name__ == "__main__":
    main()