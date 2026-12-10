"""Real conversions. Skipped automatically when LibreOffice is not installed."""

import pytest
from PIL import Image

from autocertify.core.converters.libreoffice import LibreOfficeConverter
from autocertify.core.engines import PythonEngine
from autocertify.core.outputs import pdf_placeholders
from autocertify.core.pipeline import run_job
from autocertify.core.templates import load_template

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not LibreOfficeConverter().available(), reason="LibreOffice not installed"),
]


@pytest.mark.parametrize("template", ["template_basic.docx", "template_basic.pptx"])
def test_real_conversion_to_png(tmp_path, samples, template):
    result = run_job(
        samples / template, samples / "participants_clean.csv", jobs_dir=tmp_path,
        fmt="png", engine=PythonEngine(prefer="libreoffice"),
    )
    assert len(result.generated) == 5 and not result.failed
    png = result.job.final_dir / "Priya_Nair.png"
    assert Image.open(png).size[0] > 500


@pytest.mark.parametrize("template", ["template_basic.docx", "template_basic.pptx"])
def test_the_placeholder_check_sees_real_pdfs(tmp_path, samples, template):
    """An unfilled template shows {{NAME}} in its PDF; a filled one does not."""
    converter = LibreOfficeConverter()
    suffix = samples.joinpath(template).suffix
    unfilled = tmp_path / f"unfilled{suffix}"
    filled = tmp_path / f"filled{suffix}"
    unfilled.write_bytes((samples / template).read_bytes())
    values = {"name": "Priya Nair", "role": "A", "event": "B"}
    load_template(samples / template).fill(values, filled)
    assert converter.convert_many(
        [(unfilled, tmp_path / "unfilled.pdf"), (filled, tmp_path / "filled.pdf")]
    ) == {}
    assert "name" in pdf_placeholders(tmp_path / "unfilled.pdf")
    assert pdf_placeholders(tmp_path / "filled.pdf") == set()


def test_a_picture_template_end_to_end(tmp_path, samples):
    result = run_job(
        samples / "template_image.png", samples / "participants_clean.csv", jobs_dir=tmp_path,
        fmt="png", engine=PythonEngine(prefer="libreoffice"),
        image_settings=samples / "image_settings.json",
    )
    assert len(result.generated) == 5 and not result.failed
    assert Image.open(result.job.final_dir / "Priya_Nair.png").size[0] > 500
