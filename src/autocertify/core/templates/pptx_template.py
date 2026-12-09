"""PowerPoint (.pptx) templates."""

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.util import Pt

from .base import Template, find_placeholders, replace_placeholders

SHRINK_AFTER = 28  # names longer than this many characters get a smaller font
MIN_SCALE = 0.55  # ...but never smaller than 55% of the original size


def _text_frames(shapes):
    """Every text frame on a slide: plain shapes, table cells, and shapes inside groups."""
    for shape in shapes:
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from _text_frames(shape.shapes)
        elif shape.has_text_frame:
            yield shape.text_frame
        elif getattr(shape, "has_table", False) and shape.has_table:
            for row in shape.table.rows:
                for cell in row.cells:
                    yield cell.text_frame


def _paragraphs(presentation):
    for slide in presentation.slides:
        for frame in _text_frames(slide.shapes):
            yield from frame.paragraphs


def shrink_factor(text_length):
    """1.0 for short text; smaller and smaller for long text, down to MIN_SCALE."""
    if text_length <= SHRINK_AFTER:
        return 1.0
    return max(MIN_SCALE, SHRINK_AFTER / text_length)


class PptxTemplate(Template):
    def placeholders(self):
        found = set()
        for paragraph in _paragraphs(Presentation(str(self.path))):
            found |= find_placeholders("".join(run.text for run in paragraph.runs))
        return found

    def fill(self, values, out_path):
        presentation = Presentation(str(self.path))
        name = values.get("name", "")
        for paragraph in _paragraphs(presentation):
            runs = paragraph.runs
            text = "".join(run.text for run in runs)
            new_text = replace_placeholders(text, values)
            if new_text == text:
                continue
            # PowerPoint, like Word, may split "{{NAME}}" into several runs.
            runs[0].text = new_text
            for run in runs[1:]:
                run.text = ""
            # A text box does not grow with its text, so shrink long names to fit.
            if "name" in find_placeholders(text) and runs[0].font.size is not None:
                factor = shrink_factor(len(name))
                if factor < 1.0:
                    runs[0].font.size = Pt(round(runs[0].font.size.pt * factor))
        presentation.save(str(out_path))
