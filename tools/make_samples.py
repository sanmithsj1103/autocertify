"""Create the sample Word template in samples/.  Run: python tools/make_samples.py"""

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt

SAMPLES = Path(__file__).resolve().parent.parent / "samples"


def centered(doc, pieces, size):
    """Add a centred paragraph made of several runs, like Word often does."""
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for piece in pieces:
        run = paragraph.add_run(piece)
        run.font.size = Pt(size)
    return paragraph


def main():
    SAMPLES.mkdir(exist_ok=True)
    doc = Document()
    centered(doc, ["CERTIFICATE"], 32)
    centered(doc, ["This is to certify that"], 14)
    centered(doc, ["{{NA", "ME}}"], 30)  # deliberately split into two runs
    table = doc.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = "Awarded for:"
    table.rows[0].cells[1].text = "{{ROLE}}"
    doc.sections[0].footer.paragraphs[0].text = "{{EVENT}}"
    doc.save(SAMPLES / "template_basic.docx")
    print("Created", SAMPLES / "template_basic.docx")


if __name__ == "__main__":
    main()
