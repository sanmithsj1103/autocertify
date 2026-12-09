"""What every converter (Word, PowerPoint, LibreOffice) has in common."""

from abc import ABC, abstractmethod


class ConverterUnavailable(Exception):
    """No suitable converter is installed."""


class Converter(ABC):
    key = ""  # short id used on the command line, e.g. "word"
    name = ""  # friendly name for messages
    suffixes = ()  # template types it can convert, e.g. (".docx",)

    @abstractmethod
    def available(self):
        """True if this converter can run on this computer right now."""

    @abstractmethod
    def convert_many(self, pairs):
        """Convert each (source, destination_pdf) pair.

        Returns a dict {source: error message} containing ONLY the files that failed.
        An empty dict means every file was converted.
        """
