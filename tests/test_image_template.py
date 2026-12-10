import json

import pytest
from PIL import Image
from pptx import Presentation

from autocertify.core.templates import load_template
from autocertify.core.templates.image_template import (
    ImageSettings,
    TextField,
    coerce_settings,
    image_to_pptx,
    normalize_color,
    prepared_template,
    preview_placement,
    save_settings,
)


def test_colours_are_normalised():
    assert normalize_color("#1f3864") == "#1F3864"
    assert normalize_color("rgb(31, 56, 100)") == "#1F3864"
    assert normalize_color("rgba(31, 56, 100, 1)") == "#1F3864"
    with pytest.raises(ValueError):
        normalize_color("blue")


def test_positions_are_kept_inside_the_picture():
    field = TextField(x=1.7, y=-3)
    assert (field.x, field.y) == (1.0, 0.0)


def test_a_font_size_of_zero_is_refused():
    with pytest.raises(ValueError, match="greater than zero"):
        TextField(size=0)


def test_settings_survive_a_round_trip_through_a_json_file(tmp_path):
    settings = ImageSettings([TextField(x=0.3, y=0.6, size=33, color="#112233", bold=False)])
    save_settings(settings, tmp_path / "s.json")
    assert coerce_settings(tmp_path / "s.json") == settings
    assert json.loads((tmp_path / "s.json").read_text())["version"] == 1


def test_settings_need_at_least_one_field():
    with pytest.raises(ValueError, match="at least one"):
        ImageSettings.from_dict({"fields": []})


def test_an_image_becomes_a_one_slide_presentation(tmp_path, samples):
    out = tmp_path / "t.pptx"
    image_to_pptx(samples / "template_image.png", ImageSettings([TextField(y=0.4)]), out)
    slide = Presentation(str(out)).slides[0]
    kinds = sorted(shape.shape_type.name for shape in slide.shapes)
    assert kinds == ["PICTURE", "TEXT_BOX"]
    assert load_template(out).placeholders() == {"name"}


def test_the_slide_has_the_same_shape_as_the_picture(tmp_path, samples):
    out = tmp_path / "t.pptx"
    image_to_pptx(samples / "template_image.png", None, out)
    presentation = Presentation(str(out))
    with Image.open(samples / "template_image.png") as image:
        ratio = image.size[0] / image.size[1]
    assert presentation.slide_width / presentation.slide_height == pytest.approx(ratio, rel=0.01)


def test_a_filled_image_template_still_shrinks_long_names(tmp_path, samples):
    out, filled = tmp_path / "t.pptx", tmp_path / "f.pptx"
    image_to_pptx(samples / "template_image.png", ImageSettings([TextField(size=50)]), out)
    load_template(out).fill({"name": "Krishnamurthy Subramaniam Venkataraman of Bengaluru"}, filled)
    box = next(s for s in Presentation(str(filled)).slides[0].shapes if s.has_text_frame)
    assert box.text_frame.paragraphs[0].runs[0].font.size.pt < 50


def test_prepared_template_converts_pictures_and_passes_documents_through(tmp_path, samples):
    with prepared_template(samples / "template_image.png", None) as converted:
        assert converted.suffix == ".pptx" and converted.exists()
    assert not converted.exists()  # the temporary file is cleaned up
    with prepared_template(samples / "template_basic.docx") as same:
        assert same == samples / "template_basic.docx"


def test_preview_shows_the_placement_without_changing_the_picture_size(samples):
    shown = preview_placement(samples / "template_image.png", ImageSettings([TextField(x=0.2)]))
    with Image.open(samples / "template_image.png") as original:
        assert shown.size == original.size
