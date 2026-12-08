"""Shared pieces for every template type."""

import re
from abc import ABC, abstractmethod
from pathlib import Path

# Matches {{NAME}}, {{ name }}, {{Role}} ... and captures the word inside.
PLACEHOLDER_RE = re.compile(r"\{\{\s*(\w+)\s*\}\}")


def find_placeholders(text):
    """Return the set of placeholder names (lower-case) found in a piece of text."""
    return {name.lower() for name in PLACEHOLDER_RE.findall(text)}


def replace_placeholders(text, values):
    """Replace every {{PLACEHOLDER}} that we have a value for. Unknown ones stay as they are."""
    lookup = {key.lower(): value for key, value in values.items()}

    def swap(match):
        return lookup.get(match.group(1).lower(), match.group(0))

    return PLACEHOLDER_RE.sub(swap, text)


class Template(ABC):
    """Every template type (docx, pptx, image) offers the same two actions."""

    def __init__(self, path):
        self.path = Path(path)
        if not self.path.is_file():
            raise FileNotFoundError(f"Template not found: {self.path}")

    @abstractmethod
    def placeholders(self):
        """Return the set of placeholder names used in the template."""

    @abstractmethod
    def fill(self, values, out_path):
        """Save a copy of the template with the placeholders replaced by values."""
