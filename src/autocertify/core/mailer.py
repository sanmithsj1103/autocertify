"""Sending certificates by email (SMTP)."""

import csv
import logging
import os
import smtplib
import time
from dataclasses import dataclass
from email.message import EmailMessage
from pathlib import Path

from .outputs import GENERATED, safe_cell
from .participants import EMAIL_RE

logger = logging.getLogger(__name__)

DEFAULT_SUBJECT = "Your certificate"
DEFAULT_BODY = "Dear {name},\n\nPlease find your certificate attached.\n\nRegards,\n{sender}"
TEST_MODE_LIMIT = 2  # in test mode only this many certificates are sent, to your own address
ATTACHMENT_TYPES = {
    ".pdf": ("application", "pdf"),
    ".png": ("image", "png"),
    ".jpg": ("image", "jpeg"),
    ".jpeg": ("image", "jpeg"),
}
LOG_FIELDS = ["time", "name", "email", "status", "error"]


class MailError(Exception):
    """Email could not be sent at all (bad login, server unreachable, ...)."""


@dataclass(frozen=True)
class MailSettings:
    user: str = ""
    password: str = ""
    host: str = "smtp.gmail.com"
    port: int = 465
    sender_name: str = ""
    delay: float = 1.5  # seconds between messages, to be polite to the mail server

    @classmethod
    def from_env(cls):
        return cls(
            user=os.getenv("SMTP_USER", "").strip(),
            password=os.getenv("SMTP_PASS", "").strip(),
            host=os.getenv("SMTP_HOST", "smtp.gmail.com").strip(),
            port=int(os.getenv("SMTP_PORT", "465")),
            sender_name=os.getenv("SENDER_NAME", "").strip(),
            delay=float(os.getenv("SMTP_DELAY", "1.5")),
        )

    @property
    def configured(self):
        return bool(self.user and self.password)


@dataclass
class EmailResult:
    file_base: str
    name: str
    email: str
    status: str  # "sent", "failed" or "skipped"
    error: str = ""


def _one_line(text):
    return " ".join(str(text).split())  # no line breaks: stops header injection


def build_message(settings, to, subject, body, attachment):
    attachment = Path(attachment)
    message = EmailMessage()
    sender = settings.user
    display = _one_line(settings.sender_name)
    message["From"] = f"{display} <{sender}>" if display else sender
    message["To"] = to
    message["Subject"] = _one_line(subject)
    message.set_content(body)
    kind, subtype = ATTACHMENT_TYPES.get(attachment.suffix.lower(), ("application", "octet-stream"))
    message.add_attachment(attachment.read_bytes(), maintype=kind, subtype=subtype,
                           filename=attachment.name)
    return message


def _connect(settings):
    try:
        if settings.port == 587:
            server = smtplib.SMTP(settings.host, settings.port, timeout=60)
            server.starttls()
        else:
            server = smtplib.SMTP_SSL(settings.host, settings.port, timeout=60)
        server.login(settings.user, settings.password)
        return server
    except smtplib.SMTPAuthenticationError:
        raise MailError(
            "The mail server refused the login. For Gmail, use an App Password "
            "(Google Account -> Security -> 2-Step Verification -> App passwords), "
            "not your normal password."
        ) from None
    except (OSError, smtplib.SMTPException) as error:
        where = f"{settings.host}:{settings.port}"
        raise MailError(f"Could not reach the mail server {where} ({error})") from None


def send_certificates(results, settings, subject, body, test_mode=True, only=None,
                      sleep=time.sleep):
    """Email each generated certificate. Returns a list of EmailResult.

    Test mode sends only the first few certificates, all to the sender's own address.
    `only` limits the batch to the given file_base names (used to resend the failures).
    """
    if not settings.configured:
        raise MailError("Email is not set up. Put SMTP_USER and SMTP_PASS in your .env file.")
    todo = [r for r in results if r["status"] == GENERATED]
    if only is not None:
        todo = [r for r in todo if r["file_base"] in set(only)]
    if test_mode:
        todo = todo[:TEST_MODE_LIMIT]

    outcomes = []
    server = _connect(settings) if todo else None
    try:
        sent_any = False
        for item in todo:
            to = settings.user if test_mode else item["email"]
            outcome = EmailResult(item["file_base"], item["name"], to, "skipped")
            outcomes.append(outcome)
            if not EMAIL_RE.match(to or ""):
                outcome.error = "no valid email address"
                continue
            personal = body.replace("{name}", _one_line(item["name"])).replace(
                "{sender}", _one_line(settings.sender_name) or "The Organising Team")
            if sent_any:
                sleep(settings.delay)
            try:
                message = build_message(settings, to, subject, personal, item["file"])
                try:
                    server.send_message(message)
                except smtplib.SMTPServerDisconnected:  # the server hung up: reconnect once
                    server = _connect(settings)
                    server.send_message(message)
                outcome.status = "sent"
            except (smtplib.SMTPException, OSError) as error:
                outcome.status, outcome.error = "failed", str(error)[:120]
                logger.warning("Could not email %s: %s", item["name"], error)
            sent_any = True
    finally:
        if server is not None:
            try:
                server.quit()
            except (smtplib.SMTPException, OSError):
                pass
    return outcomes


def write_email_log(path, outcomes):
    new_file = not Path(path).exists()
    with open(path, "a", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        if new_file:
            writer.writerow(LOG_FIELDS)
        stamp = time.strftime("%Y-%m-%d %H:%M:%S")
        for o in outcomes:
            writer.writerow(
                [stamp, safe_cell(o.name), safe_cell(o.email), o.status, safe_cell(o.error)])


def summarize(outcomes):
    counts = {s: sum(1 for o in outcomes if o.status == s) for s in ("sent", "failed", "skipped")}
    return counts
