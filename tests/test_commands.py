import zipfile

import pytest

from autocertify.chat import actions
from autocertify.chat.commands import handle
from autocertify.chat.intents import Intent
from autocertify.chat.session import Session
from autocertify.core.engines import PythonEngine


@pytest.fixture
def chat(tmp_path, samples, make_converter, monkeypatch):
    """A session with files loaded and a fake converter. holder['fail'] chooses who fails."""
    holder = {"fail": set()}
    monkeypatch.setattr(
        actions, "make_engine",
        lambda *a, **k: PythonEngine(converter=make_converter(fail_for=holder["fail"])),
    )
    session = Session(template=str(samples / "template_basic.docx"),
                      participants=str(samples / "participants_clean.csv"),
                      jobs_dir=str(tmp_path / "jobs"))
    session.holder = holder
    return session


def say(session, text, llm=None):
    return handle(session, text, llm)


def test_help_and_unknown(chat):
    assert "dry run" in say(chat, "help").text
    assert "didn't understand" in say(chat, "blah blah").text
    assert "GEMINI_API_KEY" in say(chat, "blah blah").text


def test_nothing_works_without_files():
    assert "template" in say(Session(), "validate").text
    assert "participant" in say(Session(template="t.docx"), "generate").text


def test_validate(chat, samples):
    assert "Validation passed: 5 people" in say(chat, "validate").text
    chat.participants = str(samples / "participants_with_issues.csv")
    text = say(chat, "validate").text
    assert "1 error(s)" in text and "row 4" in text


def test_dry_run_gives_a_preview_and_changes_nothing_else(chat):
    reply = say(chat, "dry run")
    assert reply.preview and reply.preview.endswith("preview.png")
    assert chat.certs == {}  # a dry run is not the real thing


def test_generate_as_png_remembers_the_format(chat):
    reply = say(chat, "generate as png")
    assert chat.fmt == "png" and len(chat.generated()) == 5
    assert "5 generated, 0 failed" in reply.text
    assert reply.zip_path.endswith("certificates.zip") and reply.preview
    assert len(reply.table) == 5


def test_failures_can_be_listed_and_retried(chat):
    chat.holder["fail"] = {"Priya_Nair"}
    say(chat, "generate")
    assert "Priya Nair" in say(chat, "show failed").text
    chat.holder["fail"] = set()
    reply = say(chat, "regenerate failed")
    assert "Altogether: 5 generated, 0 failed" in reply.text
    assert "No failures" in say(chat, "show failed").text
    assert "nothing to retry" in say(chat, "regenerate failed").text


def test_regenerate_one_person_keeps_everyone_else(chat):
    say(chat, "generate")
    reply = say(chat, "regenerate for priya")
    assert "1 generated" in reply.text and "Altogether: 5 generated" in reply.text
    assert len(chat.certs) == 5
    with zipfile.ZipFile(reply.zip_path) as archive:
        assert len(archive.namelist()) == 6  # five certificates and status.csv


def test_regenerate_someone_who_is_not_there(chat):
    assert "No participant matches" in say(chat, "regenerate for Nobody").text


def test_download_zip(chat):
    assert "no certificates yet" in say(chat, "download zip").text
    say(chat, "generate")
    assert say(chat, "download zip").zip_path.endswith(".zip")


def test_status(chat):
    assert "Nothing has been generated" in say(chat, "status").text
    say(chat, "generate as pdf")
    assert "5 generated, 0 failed" in say(chat, "status").text


def test_using_the_language_model_for_free_text(chat):
    class FakeLlm:
        def parse(self, text):
            return Intent("status", source="llm")

    assert "Nothing has been generated" in say(chat, "where do we stand?", FakeLlm()).text
    assert "GEMINI_API_KEY" not in say(chat, "qqq zzz", FakeLlm()).text


# ---- email ------------------------------------------------------------------------------------
def test_email_needs_certificates_and_settings(chat, fake_smtp, monkeypatch):
    assert "Generate the certificates first" in say(chat, "send email").text
    say(chat, "generate")
    monkeypatch.delenv("SMTP_USER")
    assert "Email is not set up" in say(chat, "send email").text


def test_test_mode_sends_two_to_yourself_and_writes_a_log(chat, fake_smtp):
    say(chat, "generate")
    reply = say(chat, "send email")
    assert "TEST MODE" in reply.text and "2 sent" in reply.text
    assert {m["To"] for m in fake_smtp.instances[0].sent} == {"club@example.com"}
    assert (chat.last.job.root / "email_log.csv").exists()


def test_real_sending_asks_first_and_waits_for_confirm(chat, fake_smtp):
    chat.test_mode = False
    say(chat, "generate")
    ask = say(chat, "send email")
    assert "5 people" in ask.text and "confirm" in ask.text
    assert fake_smtp.instances == []  # nothing has been sent yet
    done = say(chat, "confirm")
    assert "5 sent" in done.text
    assert len(fake_smtp.instances[0].sent) == 5


def test_cancel_and_other_commands_drop_the_question(chat, fake_smtp):
    chat.test_mode = False
    say(chat, "generate")
    say(chat, "send email")
    assert "cancelled" in say(chat, "cancel").text
    assert "nothing waiting" in say(chat, "confirm").text
    say(chat, "send email")
    say(chat, "status")  # asking something else forgets the question
    assert "nothing waiting" in say(chat, "yes").text
    assert fake_smtp.instances == []


def test_resend_only_to_the_people_whose_email_failed(chat, fake_smtp):
    chat.test_mode = False
    say(chat, "generate")
    say(chat, "send email")
    fake_smtp.fail_for = {"rahul.verma@example.com"}
    first = say(chat, "confirm")
    assert "4 sent, 1 failed" in first.text and "resend failed" in first.text
    fake_smtp.fail_for = set()
    again = say(chat, "resend failed")
    assert "1 sent" in again.text
    assert fake_smtp.instances[-1].sent[0]["To"] == "rahul.verma@example.com"
    assert "nothing to resend" in say(chat, "resend failed").text


def test_a_wrong_mail_password_is_a_message_not_a_crash(chat, fake_smtp):
    say(chat, "generate")
    fake_smtp.bad_login = True
    assert "App Password" in say(chat, "send email").text
