import csv

import pytest

from autocertify.core.mailer import MailError, MailSettings, send_certificates, write_email_log


@pytest.fixture
def results(tmp_path):
    items = []
    for name, email in [("Asha Rao", "asha@example.com"), ("Ravi K", "ravi@example.com"),
                        ("No Mail", ""), ("Bad Mail", "not-an-email"), ("Mia", "mia@example.com")]:
        pdf = tmp_path / f"{name.replace(' ', '_')}.pdf"
        pdf.write_bytes(b"%PDF-1.4 test")
        items.append({"file_base": name.replace(" ", "_"), "name": name, "email": email,
                      "status": "generated", "error": "", "file": str(pdf)})
    items.append({"file_base": "Failed", "name": "Failed", "email": "f@example.com",
                  "status": "failed", "error": "x", "file": ""})
    return items


def settings(**changes):
    base = dict(user="club@example.com", password="pw", host="smtp.test", port=465,
                sender_name="Tech Club", delay=2.0)
    return MailSettings(**{**base, **changes})


def send(results, fake_smtp, **options):
    pauses = []
    outcomes = send_certificates(results, options.pop("settings", settings()), "Your certificate",
                                 "Dear {name},\nbye {sender}", sleep=pauses.append, **options)
    return outcomes, pauses


def test_test_mode_sends_two_certificates_to_the_sender_only(results, fake_smtp):
    outcomes, _ = send(results, fake_smtp, test_mode=True)
    server = fake_smtp.instances[0]
    assert len(server.sent) == 2
    assert {m["To"] for m in server.sent} == {"club@example.com"}
    assert [o.status for o in outcomes] == ["sent", "sent"]


def test_real_mode_goes_to_each_person_and_skips_bad_addresses(results, fake_smtp):
    outcomes, _ = send(results, fake_smtp, test_mode=False)
    sent_to = [m["To"] for m in fake_smtp.instances[0].sent]
    assert sent_to == ["asha@example.com", "ravi@example.com", "mia@example.com"]
    assert [o.status for o in outcomes] == ["sent", "sent", "skipped", "skipped", "sent"]
    assert "no valid email" in outcomes[2].error


def test_failed_certificates_are_never_emailed(results, fake_smtp):
    outcomes, _ = send(results, fake_smtp, test_mode=False)
    assert "Failed" not in [o.name for o in outcomes]


def test_the_message_is_personal_and_has_the_certificate_attached(results, fake_smtp):
    send(results, fake_smtp, test_mode=False)
    message = fake_smtp.instances[0].sent[0]
    assert message["From"] == "Tech Club <club@example.com>"
    assert message["Subject"] == "Your certificate"
    text = message.get_body().get_content()
    assert "Dear Asha Rao," in text and "bye Tech Club" in text
    attachment = next(message.iter_attachments())
    assert attachment.get_filename() == "Asha_Rao.pdf"
    assert attachment.get_content_type() == "application/pdf"


def test_there_is_a_pause_between_messages_but_not_before_the_first(results, fake_smtp):
    _, pauses = send(results, fake_smtp, test_mode=False)
    assert pauses == [2.0, 2.0]  # three real messages -> two pauses


def test_one_refused_recipient_does_not_stop_the_rest(results, fake_smtp):
    fake_smtp.fail_for = {"ravi@example.com"}
    outcomes, _ = send(results, fake_smtp, test_mode=False)
    assert [o.status for o in outcomes][:2] == ["sent", "failed"]
    assert outcomes[4].status == "sent"


def test_only_limits_the_batch_to_some_people(results, fake_smtp):
    outcomes, _ = send(results, fake_smtp, test_mode=False, only=["Ravi_K"])
    assert [o.name for o in outcomes] == ["Ravi K"]


def test_line_breaks_in_a_name_cannot_inject_headers(results, fake_smtp):
    results[0]["name"] = "Asha\r\nBcc: evil@example.com"
    send(results, fake_smtp, test_mode=False)
    message = fake_smtp.instances[0].sent[0]
    assert message["Bcc"] is None
    assert "\r\n" not in message.get_body().get_content().splitlines()[0]


def test_a_wrong_password_gives_a_clear_message(results, fake_smtp):
    fake_smtp.bad_login = True
    with pytest.raises(MailError, match="App Password"):
        send(results, fake_smtp)


def test_no_settings_no_email(results, fake_smtp):
    with pytest.raises(MailError, match="SMTP_USER"):
        send(results, fake_smtp, settings=MailSettings())


def test_png_and_jpg_attachments_get_the_right_type(results, fake_smtp, tmp_path):
    for item, suffix in zip(results[:2], (".png", ".jpg"), strict=True):
        picture = tmp_path / f"p{suffix}"
        picture.write_bytes(b"x")
        item["file"] = str(picture)
    send(results, fake_smtp, test_mode=False)
    types = [next(m.iter_attachments()).get_content_type() for m in fake_smtp.instances[0].sent[:2]]
    assert types == ["image/png", "image/jpeg"]


def test_the_email_log_is_written_safely(results, fake_smtp, tmp_path):
    results[0]["name"] = "=HYPERLINK(\"http://evil\")"
    outcomes, _ = send(results, fake_smtp, test_mode=False)
    write_email_log(tmp_path / "log.csv", outcomes)
    rows = list(csv.reader((tmp_path / "log.csv").open(encoding="utf-8")))
    assert rows[0] == ["time", "name", "email", "status", "error"]
    assert rows[1][1].startswith("'=")
