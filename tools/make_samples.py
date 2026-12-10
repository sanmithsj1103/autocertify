"""Create the sample templates in samples/.  Run: python tools/make_samples.py"""

import json
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt
from PIL import Image, ImageDraw, ImageFont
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


def _font(size):
    for name in ("georgiab.ttf", "arialbd.ttf", "DejaVuSerif-Bold.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def make_image():
    """A certificate background picture with no name on it."""
    width, height = 2000, 1414  # A4 landscape proportions
    image = Image.new("RGB", (width, height), "#FFFDF6")
    draw = ImageDraw.Draw(image)
    for inset, line in ((40, 14), (78, 4)):
        draw.rectangle([inset, inset, width - inset, height - inset], outline="#B08928", width=line)
    draw.text((width / 2, 250), "CERTIFICATE", fill="#1F3864", font=_font(150), anchor="mm")
    draw.text((width / 2, 400), "OF PARTICIPATION", fill="#B08928", font=_font(60), anchor="mm")
    draw.text((width / 2, 560), "This certificate is proudly presented to", fill="#555555",
              font=_font(48), anchor="mm")
    draw.line([(width * 0.25, 800), (width * 0.75, 800)], fill="#1F3864", width=3)
    draw.text((width / 2, 960), "in recognition of their valuable contribution",
              fill="#555555", font=_font(46), anchor="mm")
    draw.text((width / 2, 1200), "Organising Committee", fill="#555555",
              font=_font(40), anchor="mm")
    image.save(SAMPLES / "template_image.png")
    print("Created", SAMPLES / "template_image.png")


def make_image_settings():
    settings = {
        "version": 1,
        "fields": [{"text": "{{NAME}}", "x": 0.5, "y": 0.49, "size": 54, "color": "#1F3864",
                    "bold": True, "font": "Georgia", "width": 0.92}],
    }
    (SAMPLES / "image_settings.json").write_text(json.dumps(settings, indent=2), encoding="utf-8")
    print("Created", SAMPLES / "image_settings.json")


def main():
    SAMPLES.mkdir(exist_ok=True)
    make_docx()
    make_pptx()
    make_image()
    make_image_settings()


if __name__ == "__main__":
    main()
