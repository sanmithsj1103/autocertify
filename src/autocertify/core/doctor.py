"""`autocertify doctor`: checks what this computer can do and says how to fix what it can't."""

import os
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from PIL import ImageFont

from .converters import all_converters
from .engines.uipath_engine import find_package, find_robot
from .mailer import MailSettings

OK, WARN, FAIL = "ok", "warn", "fail"
FONT_FILES = {"Calibri": "calibri.ttf", "Arial": "arial.ttf", "Georgia": "georgia.ttf",
              "Times New Roman": "times.ttf"}


@dataclass(frozen=True)
class Check:
    name: str
    status: str  # "ok", "warn" (optional thing missing) or "fail" (cannot work)
    detail: str
    hint: str = ""


def check_python():
    version = ".".join(map(str, sys.version_info[:3]))
    if sys.version_info >= (3, 11):
        return Check("Python", OK, version)
    return Check("Python", FAIL, version, "AutoCertify needs Python 3.11 or newer.")


def _can_convert(suffix):
    return any(c.available() for c in all_converters() if suffix in c.suffixes)


def check_converters():
    found = {c.name: c.available() for c in all_converters()}
    detail = ", ".join(f"{name}: {'yes' if ok else 'no'}" for name, ok in found.items())
    docx_ok, pptx_ok = _can_convert(".docx"), _can_convert(".pptx")
    if docx_ok and pptx_ok:
        return Check("PDF conversion", OK, detail)
    missing = " and ".join(k for k, v in ((".docx", docx_ok), (".pptx", pptx_ok)) if not v)
    return Check("PDF conversion", FAIL, f"{detail}; nothing can convert {missing} files",
                 "Install Microsoft Office (Windows, plus 'pip install pywin32') or LibreOffice: "
                 "https://www.libreoffice.org/download/")


def check_uipath():
    robot = find_robot()
    if not robot:
        return Check("UiPath robot", WARN, "UiRobot.exe not found (optional)",
                     "Only needed for the UiPath engine. Install UiPath Studio or set UIROBOT_EXE.")
    try:
        package = find_package().name
    except Exception:
        return Check("UiPath robot", WARN, f"robot found ({robot}) but no published package",
                     "Publish AutoCertifyEngine from Studio into uipath/packages.")
    return Check("UiPath robot", OK, f"{robot}; package {package}")


def check_email():
    if MailSettings.from_env().configured:
        return Check("Email", OK, "SMTP_USER and SMTP_PASS are set")
    return Check("Email", WARN, "not set up (optional)",
                 "To email certificates, put SMTP_USER and SMTP_PASS in .env (Gmail App Password).")


def check_gemini():
    if os.getenv("GEMINI_API_KEY", "").strip():
        return Check("Free-text commands", OK, "GEMINI_API_KEY is set")
    return Check("Free-text commands", WARN, "no GEMINI_API_KEY (optional)",
                 "The usual commands work without it. A free key adds understanding of free text.")


def check_jobs_folder(jobs_dir="jobs"):
    folder = Path(jobs_dir)
    try:
        folder.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=folder):
            pass
    except OSError as error:
        return Check("Jobs folder", FAIL, f"{folder.resolve()} is not writable ({error})",
                     "Choose another folder with --jobs-dir.")
    return Check("Jobs folder", OK, str(folder.resolve()))


def check_fonts():
    found, missing = [], []
    for name, file in FONT_FILES.items():
        try:
            ImageFont.truetype(file, 12)
            found.append(name)
        except OSError:
            missing.append(name)
    if not missing:
        return Check("Fonts", OK, ", ".join(found))
    return Check("Fonts", WARN, f"not installed here: {', '.join(missing)}",
                 "A template that uses a missing font is drawn with a substitute, so the "
                 "certificate may look different. Install the font, or pick another.")


def run_checks(jobs_dir="jobs"):
    return [check_python(), check_converters(), check_uipath(), check_email(), check_gemini(),
            check_fonts(), check_jobs_folder(jobs_dir)]
