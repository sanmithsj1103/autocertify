"""Shared test helpers."""

import csv
import json
import subprocess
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


def make_text_pdf(path, text):
    """Write a minimal one-page PDF that really contains `text` (so we can test reading it)."""
    stream = f"BT /F1 24 Tf 50 150 Td ({text}) Tj ET"
    path.write_bytes(
        (
            "%PDF-1.4\n"
            "1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
            "2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
            "3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 400 300]/Contents 4 0 R"
            "/Resources<</Font<</F1 5 0 R>>>>>>endobj\n"
            f"4 0 obj<</Length {len(stream)}>>stream\n{stream}\nendstream endobj\n"
            "5 0 obj<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>endobj\n"
            "trailer<</Root 1 0 R>>\n%%EOF\n"
        ).encode("latin-1")
    )


class FakeRobot:
    """Pretends to be UiRobot.exe running the AutoCertifyEngine package.

    It does what the real robot is supposed to do: read input/participants.csv, make one PDF
    per person in output/pdf/, and write output/engine_status.csv. Nothing else.
    """

    def __init__(self, fail_for=(), write_status=True, returncode=0, raises=None):
        self.fail_for = set(fail_for)
        self.write_status = write_status
        self.returncode = returncode
        self.raises = raises
        self.commands = []

    def __call__(self, command, timeout):
        self.commands.append(command)
        if self.raises:
            raise self.raises
        arguments = json.loads(command[command.index("--input") + 1])
        root = Path(arguments["in_JobFolder"])
        with open(root / "input" / "participants.csv", newline="", encoding="utf-8-sig") as handle:
            rows = list(csv.DictReader(handle))
        status = []
        for row in rows:
            base = row["file_base"]
            if base in self.fail_for:
                status.append((base, "failed", "fake robot failure"))
                continue
            pdf = root / "output" / "pdf" / f"{base}.pdf"
            Image.new("RGB", (400, 300), "white").save(pdf, "PDF")
            status.append((base, "ok", ""))
        if self.write_status:
            status_file = root / "output" / "engine_status.csv"
            with open(status_file, "w", newline="", encoding="utf-8") as out:
                writer = csv.writer(out)
                writer.writerow(["file_base", "status", "error"])
                writer.writerows(status)
        return subprocess.CompletedProcess(command, self.returncode, stdout="", stderr="")


@pytest.fixture
def robot_files(tmp_path):
    """A pretend UiRobot.exe and a pretend published package, so the engine can find them."""
    exe = tmp_path / "UiRobot.exe"
    exe.write_text("")
    packages = tmp_path / "packages"
    packages.mkdir()
    (packages / "AutoCertifyEngine.1.0.0.nupkg").write_text("")
    return exe, packages


@pytest.fixture
def text_pdf():
    return make_text_pdf


@pytest.fixture
def make_robot():
    return FakeRobot


class FakeSMTP:
    """A pretend mail server that remembers what it was asked to send."""

    instances = []
    fail_for = set()  # recipient addresses the server refuses
    bad_login = False

    def __init__(self, host, port, timeout=None):
        self.host, self.port = host, port
        self.sent, self.closed = [], False
        FakeSMTP.instances.append(self)

    def starttls(self):
        pass

    def login(self, user, password):
        if FakeSMTP.bad_login:
            import smtplib

            raise smtplib.SMTPAuthenticationError(535, b"bad credentials")

    def send_message(self, message):
        import smtplib

        if message["To"] in FakeSMTP.fail_for:
            raise smtplib.SMTPRecipientsRefused({message["To"]: (550, b"no such user")})
        self.sent.append(message)

    def quit(self):
        self.closed = True


@pytest.fixture
def fake_smtp(monkeypatch):
    import smtplib

    FakeSMTP.instances, FakeSMTP.fail_for, FakeSMTP.bad_login = [], set(), False
    monkeypatch.setattr(smtplib, "SMTP_SSL", FakeSMTP)
    monkeypatch.setattr(smtplib, "SMTP", FakeSMTP)
    monkeypatch.setenv("SMTP_USER", "club@example.com")
    monkeypatch.setenv("SMTP_PASS", "app-password")
    monkeypatch.setenv("SMTP_DELAY", "0")
    return FakeSMTP
