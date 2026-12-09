"""Real conversions. Skipped automatically when LibreOffice is not installed."""

import pytest
from PIL import Image

from autocertify.core.converters.libreoffice import LibreOfficeConverter
from autocertify.core.engines import PythonEngine
from autocertify.core.pipeline import run_job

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
