from pathlib import Path

import pytest
from docx import Document
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

from autocertify.core.templates import find_placeholders, load_template, replace_placeholders

SAMPLES = Path(__file__).resolve().parent.parent / "samples"


# ---- the text helpers (no Word involved) -----------------------------------
def test_find_placeholders():
    assert find_placeholders("Hi {{NAME}}, role {{ Role }}, {{name}}") == {"name", "role"}


def test_replace_placeholders_ignores_case_and_spaces():
    assert replace_placeholders("Hi {{name}} {{ NAME }}", {"NAME": "Asha"}) == "Hi Asha Asha"


def test_unknown_placeholders_are_left_alone():
    assert replace_placeholders("{{NAME}} {{EVENT}}", {"name": "Asha"}) == "Asha {{EVENT}}"


def test_value_with_special_characters_is_inserted_literally():
    assert replace_placeholders("{{NAME}}", {"name": r"A\1 & <B>"}) == r"A\1 & <B>"


# ---- docx -------------------------------------------------------------------
def all_text(path):
    doc = Document(str(path))
    texts = [p.text for p in doc.paragraphs]
    for table in doc.tables:
        texts += [c.text for row in table.rows for c in row.cells]
    texts += [p.text for p in doc.sections[0].footer.paragraphs]
    return "\n".join(texts)


def test_docx_finds_placeholders_in_body_table_and_footer():
    template = load_template(SAMPLES / "template_basic.docx")
    assert template.placeholders() == {"name", "role", "event"}


def test_docx_fill_handles_split_runs_tables_and_footers(tmp_path):
    out = tmp_path / "out.docx"
    load_template(SAMPLES / "template_basic.docx").fill(
        {"name": "Priya Nair", "role": "Winner", "event": "Hack 2026"}, out
    )
    text = all_text(out)
    assert "Priya Nair" in text
    assert "Winner" in text
    assert "Hack 2026" in text
    assert "{{" not in text


def test_docx_fill_does_not_change_the_original(tmp_path):
    before = (SAMPLES / "template_basic.docx").read_bytes()
    load_template(SAMPLES / "template_basic.docx").fill({"name": "X"}, tmp_path / "out.docx")
    assert (SAMPLES / "template_basic.docx").read_bytes() == before


def test_docx_text_box_inside_a_paragraph(tmp_path):
    """A paragraph that contains a text box (which holds its own paragraph)."""
    doc = Document()
    paragraph = doc.add_paragraph("Outer {{ROLE}}")
    box = parse_xml(
        f'<w:r {nsdecls("w")}><w:pict><w:txbxContent>'
        "<w:p><w:r><w:t>Inner {{NAME}}</w:t></w:r></w:p>"
        "</w:txbxContent></w:pict></w:r>"
    )
    paragraph._p.append(box)
    source = tmp_path / "t.docx"
    doc.save(source)

    template = load_template(source)
    assert template.placeholders() == {"name", "role"}
    out = tmp_path / "out.docx"
    template.fill({"name": "Asha", "role": "Winner"}, out)

    xml = Document(str(out)).element.xml
    assert "Inner Asha" in xml
    assert "Outer Winner" in xml


def test_unsupported_template_type(tmp_path):
    f = tmp_path / "t.txt"
    f.write_text("x")
    with pytest.raises(ValueError, match="Unsupported"):
        load_template(f)


def test_missing_template_file():
    with pytest.raises(FileNotFoundError):
        load_template(SAMPLES / "nope.docx")
