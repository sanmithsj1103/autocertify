"""LibreOffice (headless): works on Windows, macOS and Linux, for .docx and .pptx."""

import logging
import os
import shutil
import subprocess
import tempfile
from collections import defaultdict
from pathlib import Path

from .base import Converter

logger = logging.getLogger(__name__)

COMMON_PATHS = (
    r"C:\Program Files\LibreOffice\program\soffice.exe",
    r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
    "/Applications/LibreOffice.app/Contents/MacOS/soffice",
    "/usr/bin/soffice",
    "/usr/local/bin/soffice",
)


def find_soffice():
    override = os.getenv("AUTOCERTIFY_SOFFICE")
    if override and Path(override).exists():
        return override
    on_path = shutil.which("soffice")
    if on_path:
        return on_path
    for candidate in COMMON_PATHS:
        if Path(candidate).exists():
            return candidate
    return None


class LibreOfficeConverter(Converter):
    key = "libreoffice"
    name = "LibreOffice"
    suffixes = (".docx", ".pptx")

    def available(self):
        return find_soffice() is not None

    def convert_many(self, pairs):
        soffice = find_soffice()
        by_folder = defaultdict(list)
        for source, destination in pairs:
            by_folder[destination.parent].append((source, destination))

        failures = {}
        for out_dir, group in by_folder.items():
            out_dir.mkdir(parents=True, exist_ok=True)
            # A private profile folder lets this run even if LibreOffice is already open.
            profile = Path(tempfile.mkdtemp(prefix="autocertify_lo_"))
            command = [
                soffice,
                f"-env:UserInstallation={profile.as_uri()}",
                "--headless",
                "--convert-to", "pdf",
                "--outdir", str(out_dir),
                *[str(source) for source, _ in group],
            ]
            logger.debug("Running: %s", " ".join(command))
            try:
                done = subprocess.run(
                    command, capture_output=True, text=True, timeout=120 + 10 * len(group)
                )
                logger.debug("LibreOffice output: %s %s", done.stdout.strip(), done.stderr.strip())
            except subprocess.TimeoutExpired:
                for source, _ in group:
                    failures[source] = "LibreOffice took too long and was stopped"
                continue
            finally:
                shutil.rmtree(profile, ignore_errors=True)

            for source, destination in group:
                made = out_dir / f"{source.stem}.pdf"  # LibreOffice names the PDF after the source
                if made != destination and made.exists():
                    made.replace(destination)
                if not destination.exists():
                    failures[source] = "LibreOffice did not produce a PDF"
        return failures
