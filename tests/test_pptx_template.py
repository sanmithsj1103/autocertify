import pytest
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

from autocertify.core.templates import load_template
from autocertify.core.templates.pptx_template import SHRINK_AFTER, shrink_factor


def all_paragraphs(path):
    """Every paragraph in the file, including inside groups and tables."""

    def walk(shapes):
        for shape in shapes:
            if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
                yield from walk(shape.shapes)
            elif shape.has_text_frame:
                yield from shape.text_frame.paragraphs
            elif getattr(shape, "has_table", False) and shape.has_table:
                for row in shape.table.rows:
                    for cell in row.cells:
                        yield from cell.text_frame.paragraphs

    for slide in Presentation(str(path)).slides:
        yield from walk(slide.shapes)


def all_text(path):
    return "\n".join(p.text for p in all_paragraphs(path))


def test_finds_placeholders_in_textbox_table_and_group(samples):
    found = load_template(samples / "template_basic.pptx").placeholders()
    assert found == {"name", "role", "event"}


def test_fill_handles_split_runs_tables_and_groups(tmp_path, samples):
    out = tmp_path / "out.pptx"
    values = {"name": "Priya Nair", "role": "Winner", "event": "Hack 2026"}
    load_template(samples / "template_basic.pptx").fill(values, out)
    text = all_text(out)
    for expected in ("Priya Nair", "Winner", "Hack 2026"):
        assert expected in text
    assert "{{" not in text


def test_original_template_is_not_changed(tmp_path, samples):
    before = (samples / "template_basic.pptx").read_bytes()
    load_template(samples / "template_basic.pptx").fill({"name": "X"}, tmp_path / "out.pptx")
    assert (samples / "template_basic.pptx").read_bytes() == before


def find_paragraph(path, text):
    return next(p for p in all_paragraphs(path) if p.text == text)


def test_short_name_keeps_its_font_size(tmp_path, samples):
    out = tmp_path / "out.pptx"
    load_template(samples / "template_basic.pptx").fill({"name": "Asha Rao"}, out)
    assert find_paragraph(out, "Asha Rao").runs[0].font.size.pt == 40


def test_long_name_gets_a_smaller_font(tmp_path, samples):
    out = tmp_path / "out.pptx"
    long_name = "Krishnamurthy Subramaniam Venkataraman of Bengaluru"
    load_template(samples / "template_basic.pptx").fill({"name": long_name}, out)
    assert find_paragraph(out, long_name).runs[0].font.size.pt < 40


@pytest.mark.parametrize(
    "length, expected",
    [(5, 1.0), (SHRINK_AFTER, 1.0), (35, 0.8), (56, 0.55), (500, 0.55)],
)
def test_shrink_factor(length, expected):
    assert shrink_factor(length) == pytest.approx(expected)
