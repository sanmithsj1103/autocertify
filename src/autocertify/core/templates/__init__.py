"""Template loading: pick the right class from the file extension."""

from pathlib import Path

from .base import Template, find_placeholders, replace_placeholders
from .docx_template import DocxTemplate

SUPPORTED = {".docx": DocxTemplate}


def load_template(path):
    suffix = Path(path).suffix.lower()
    try:
        template_class = SUPPORTED[suffix]
    except KeyError:
        supported = ", ".join(sorted(SUPPORTED))
        raise ValueError(f"Unsupported template type '{suffix}'. Supported: {supported}") from None
    return template_class(path)


__all__ = ["SUPPORTED", "Template", "find_placeholders", "load_template", "replace_placeholders"]
