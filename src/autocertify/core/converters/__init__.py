"""Choosing the converter that turns a filled Word/PowerPoint file into a PDF."""

from .base import Converter, ConverterUnavailable
from .libreoffice import LibreOfficeConverter
from .powerpoint import PowerPointConverter
from .word import WordConverter

CHOICES = ("auto", "word", "powerpoint", "libreoffice")

INSTALL_HELP = (
    "Install Microsoft Word/PowerPoint (Windows, plus 'pip install pywin32'), "
    "or install LibreOffice from https://www.libreoffice.org/download/"
)


def all_converters():
    # Order matters: Office first (best fidelity), LibreOffice as the fallback.
    return [WordConverter(), PowerPointConverter(), LibreOfficeConverter()]


def pick_converter(suffix, prefer="auto"):
    candidates = [c for c in all_converters() if suffix in c.suffixes]
    if prefer != "auto":
        candidates = [c for c in candidates if c.key == prefer]
    for converter in candidates:
        if converter.available():
            return converter
    tried = ", ".join(c.name for c in candidates) or f"none handle '{suffix}'"
    raise ConverterUnavailable(
        f"No converter available for '{suffix}' files (tried: {tried}). {INSTALL_HELP}"
    )


__all__ = ["CHOICES", "Converter", "ConverterUnavailable", "all_converters", "pick_converter"]
