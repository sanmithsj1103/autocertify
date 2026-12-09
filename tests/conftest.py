"""Shared test helpers."""

from pathlib import Path

import pytest
from PIL import Image

SAMPLES = Path(__file__).resolve().parent.parent / "samples"


class FakeConverter:
    """Pretends to be Word/LibreOffice: writes a blank one-page PDF for every file.

    Lets us test the whole pipeline on any computer, with no Office installed.
    """

    key = "fake"
    name = "Fake converter"
    suffixes = (".docx", ".pptx")

    def __init__(self, fail_for=()):
        self.fail_for = set(fail_for)  # file names (without extension) that should fail

    def available(self):
        return True

    def convert_many(self, pairs):
        failures = {}
        for source, destination in pairs:
            if source.stem in self.fail_for:
                failures[source] = "fake failure"
                continue
            destination.parent.mkdir(parents=True, exist_ok=True)
            Image.new("RGB", (400, 300), "white").save(destination, "PDF")
        return failures


@pytest.fixture
def samples():
    return SAMPLES


@pytest.fixture
def make_converter():
    return FakeConverter
