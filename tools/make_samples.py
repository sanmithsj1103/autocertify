"""Create the sample templates in samples/.  Run: python tools/make_samples.py"""

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt
from pptx import Presentation
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches
from pptx.util import Pt as PptPt

SAMPLES = Path(__file__).resolve().parent.parent / "samples"


def centered(doc, pieces, size):
    """Add a centred paragraph made of several runs, like Word often does."""
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for piece in pieces:
        run = paragraph.add_run(piece)
        run.font.size = Pt(size)
    return paragraph


def make_docx():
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


def add_text(shapes, left, top, width, height, pieces, size):
    """Add a centred text box whose text is split into several runs."""
    frame = shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height)).text_frame
    frame.word_wrap = True
    paragraph = frame.paragraphs[0]
    paragraph.alignment = PP_ALIGN.CENTER
    for piece in pieces:
        run = paragraph.add_run()
        run.text = piece
        run.font.size = PptPt(size)
    return frame


def make_pptx():
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # blank layout
    add_text(slide.shapes, 1, 0.8, 11.3, 1.2, ["CERTIFICATE"], 44)
    add_text(slide.shapes, 1, 2.2, 11.3, 0.8, ["This is to certify that"], 20)
    add_text(slide.shapes, 1, 3.0, 11.3, 1.2, ["{{NA", "ME}}"], 40)  # split into two runs
    table = slide.shapes.add_table(1, 2, Inches(3.5), Inches(4.6), Inches(6.3), Inches(0.6)).table
    table.cell(0, 0).text = "Awarded for:"
    table.cell(0, 1).text = "{{ROLE}}"
    group = slide.shapes.add_group_shape()  # a shape inside a group
    add_text(group.shapes, 1, 6.2, 11.3, 0.8, ["{{EVENT}}"], 22)
    prs.save(SAMPLES / "template_basic.pptx")
    print("Created", SAMPLES / "template_basic.pptx")


def main():
    SAMPLES.mkdir(exist_ok=True)
    make_docx()
    make_pptx()


if __name__ == "__main__":
    main()
