import pytest

from autocertify.core.converters import ConverterUnavailable, pick_converter
from autocertify.core.converters.libreoffice import LibreOfficeConverter
from autocertify.core.converters.powerpoint import PowerPointConverter
from autocertify.core.converters.word import WordConverter


def set_available(monkeypatch, word=False, powerpoint=False, libreoffice=False):
    monkeypatch.setattr(WordConverter, "available", lambda self: word)
    monkeypatch.setattr(PowerPointConverter, "available", lambda self: powerpoint)
    monkeypatch.setattr(LibreOfficeConverter, "available", lambda self: libreoffice)


def test_office_is_preferred_when_present(monkeypatch):
    set_available(monkeypatch, word=True, powerpoint=True, libreoffice=True)
    assert pick_converter(".docx").key == "word"
    assert pick_converter(".pptx").key == "powerpoint"


def test_libreoffice_is_the_fallback(monkeypatch):
    set_available(monkeypatch, libreoffice=True)
    assert pick_converter(".docx").key == "libreoffice"
    assert pick_converter(".pptx").key == "libreoffice"


def test_a_specific_converter_can_be_requested(monkeypatch):
    set_available(monkeypatch, word=True, libreoffice=True)
    assert pick_converter(".docx", prefer="libreoffice").key == "libreoffice"


def test_clear_message_when_nothing_is_installed(monkeypatch):
    set_available(monkeypatch)
    with pytest.raises(ConverterUnavailable, match="LibreOffice"):
        pick_converter(".docx")


def test_word_cannot_convert_a_pptx(monkeypatch):
    set_available(monkeypatch, word=True)
    with pytest.raises(ConverterUnavailable):
        pick_converter(".pptx")
