from autocertify.cli import main
from autocertify.core import doctor
from autocertify.core.converters.libreoffice import LibreOfficeConverter
from autocertify.core.converters.powerpoint import PowerPointConverter
from autocertify.core.converters.word import WordConverter


def converters(monkeypatch, word=False, powerpoint=False, libreoffice=False):
    monkeypatch.setattr(WordConverter, "available", lambda self: word)
    monkeypatch.setattr(PowerPointConverter, "available", lambda self: powerpoint)
    monkeypatch.setattr(LibreOfficeConverter, "available", lambda self: libreoffice)


def test_office_alone_is_enough(monkeypatch):
    converters(monkeypatch, word=True, powerpoint=True)
    assert doctor.check_converters().status == "ok"


def test_libreoffice_alone_is_enough(monkeypatch):
    converters(monkeypatch, libreoffice=True)
    assert doctor.check_converters().status == "ok"


def test_nothing_installed_is_a_failure_with_advice(monkeypatch):
    converters(monkeypatch)
    check = doctor.check_converters()
    assert check.status == "fail" and "LibreOffice" in check.hint


def test_word_without_powerpoint_cannot_do_pptx(monkeypatch):
    converters(monkeypatch, word=True)
    check = doctor.check_converters()
    assert check.status == "fail" and ".pptx" in check.detail


def test_email_and_gemini_are_optional(monkeypatch):
    for variable in ("SMTP_USER", "SMTP_PASS", "GEMINI_API_KEY"):
        monkeypatch.delenv(variable, raising=False)
    assert doctor.check_email().status == "warn"
    assert doctor.check_gemini().status == "warn"
    monkeypatch.setenv("SMTP_USER", "a@b.com")
    monkeypatch.setenv("SMTP_PASS", "x")
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    assert doctor.check_email().status == "ok" and doctor.check_gemini().status == "ok"


def test_secrets_are_never_printed(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "super-secret-value")
    monkeypatch.setenv("SMTP_PASS", "another-secret")
    text = " ".join(f"{c.detail} {c.hint}" for c in doctor.run_checks())
    assert "super-secret-value" not in text and "another-secret" not in text


def test_the_jobs_folder_check(tmp_path):
    assert doctor.check_jobs_folder(tmp_path / "jobs").status == "ok"
    blocker = tmp_path / "file"
    blocker.write_text("x")
    assert doctor.check_jobs_folder(blocker / "jobs").status == "fail"


def test_the_doctor_command_reports_and_sets_the_exit_code(monkeypatch, tmp_path, capsys):
    converters(monkeypatch, libreoffice=True)
    assert main(["doctor", "--jobs-dir", str(tmp_path)]) == 0
    assert "[ OK ] PDF conversion" in capsys.readouterr().out
    converters(monkeypatch)
    assert main(["doctor", "--jobs-dir", str(tmp_path)]) == 1
    assert "problem(s) to fix" in capsys.readouterr().out
