"""The things the chat can do. Each action returns a Reply and contains no screen code."""

import logging

from autocertify.core import mailer, outputs
from autocertify.core.converters import ConverterUnavailable
from autocertify.core.engines import (
    EngineError,
    FallbackEngine,
    PythonEngine,
    UiPathEngine,
)
from autocertify.core.participants import EMAIL_RE
from autocertify.core.pipeline import ValidationFailed, check_inputs, run_job
from autocertify.core.reporting import format_blocking, format_issues, format_result

from .session import Reply

logger = logging.getLogger(__name__)

FRIENDLY_ERRORS = (
    ValidationFailed, EngineError, ConverterUnavailable, mailer.MailError, ValueError,
    FileNotFoundError,
)

HELP = (
    "Here is what you can ask me:\n"
    "- **validate**: check your files for problems\n"
    "- **dry run**: make one sample and show it\n"
    "- **generate** (add `as png`, `as jpg` or `as pdf`): make everyone's certificate\n"
    "- **download zip**: get all certificates in one file\n"
    "- **send email**: email the certificates (test mode sends 2 to yourself)\n"
    "- **show failed**, **status**\n"
    "- **regenerate for Priya**, **regenerate failed**\n"
    "- **resend failed**: email again to people whose email failed\n"
    "- **use uipath** / **use python**: choose the engine\n"
    "- **confirm** / **cancel**: answer when I ask before emailing everyone"
)


def make_engine(name, prefill=False, fallback=True):
    """Build the engine the user picked."""
    if name == "uipath":
        engine = UiPathEngine(prefill=prefill)
        return FallbackEngine(engine, PythonEngine()) if fallback else engine
    return PythonEngine()


def missing_inputs(session):
    if not session.template:
        return Reply("Please upload a certificate template first.")
    if not session.participants:
        return Reply("Please upload the participant list (.csv or .xlsx) first.")
    return None


def guarded(action):
    """Turn any error into a chat message instead of a crash."""

    def wrapper(session, *args, **kwargs):
        problem = missing_inputs(session) if action.needs_files else None
        if problem:
            return problem
        try:
            return action(session, *args, **kwargs)
        except ValidationFailed as error:
            return Reply(format_blocking(error.issues))
        except FRIENDLY_ERRORS as error:
            return Reply(f"That didn't work: {error}")
        except Exception as error:
            logger.exception("Unexpected error in %s", action.__name__)
            return Reply(f"Something unexpected went wrong: {error}")

    wrapper.__name__ = action.__name__
    wrapper.__wrapped__ = action
    return wrapper


def needs_files(flag):
    def mark(action):
        action.needs_files = flag
        return action

    return mark


# --------------------------------------------------------------------- checking
@guarded
@needs_files(True)
def validate(session):
    rows, issues = check_inputs(session.template, session.participants, session.look)
    return Reply(format_issues(issues, len(rows)))


# ------------------------------------------------------------------- generating
def _run(session, dry_run, only=None):
    return run_job(
        session.template, session.participants, jobs_dir=session.jobs_dir, fmt=session.fmt,
        engine=make_engine(session.engine, session.prefill, session.fallback),
        dry_run=dry_run, image_settings=session.look, only=only, make_archive=False,
    )


@guarded
@needs_files(True)
def dry_run(session):
    result = _run(session, dry_run=True)
    text = format_result(result, dry_run=True)
    if result.preview:
        text += "\nThe preview is on the right. If it looks right, say **generate**."
    return Reply(text, preview=str(result.preview) if result.preview else None,
                 table=[[r["name"], r["status"], r["error"]] for r in result.results])


@guarded
@needs_files(True)
def generate(session, only=None, label=None):
    result = _run(session, dry_run=False, only=only)
    if only:
        session.certs.update({r["file_base"]: r for r in result.results})
    else:
        session.certs = {r["file_base"]: r for r in result.results}
    session.last, session.pending = result, None
    zip_path = None
    if session.generated():
        zip_path = outputs.build_zip(result.job.root / "certificates.zip",
                                     list(session.certs.values()))
    text = format_result(result, label=label)
    if only:
        text += (f"\nAltogether: {len(session.generated())} generated, "
                 f"{len(session.failed())} failed.")
    text += "\nSay **download zip** or **send email** when you are ready."
    return Reply(text, preview=str(result.preview) if result.preview else None,
                 table=session.table(), zip_path=str(zip_path) if zip_path else None)


@guarded
@needs_files(True)
def regenerate(session, names):
    return generate.__wrapped__(session, only=list(names), label="Regenerated")


@guarded
@needs_files(True)
def regenerate_failed(session):
    failed = [c["file_base"] for c in session.failed()]
    if not failed:
        return Reply("There is nothing to retry. No certificate has failed.")
    return generate.__wrapped__(session, only=failed, label="Retried the failed ones")


# ---------------------------------------------------------------------- results
@guarded
@needs_files(False)
def download_zip(session):
    if not session.generated():
        return Reply("There are no certificates yet. Say **generate** first.")
    path = outputs.build_zip(session.last.job.root / "certificates.zip",
                             list(session.certs.values()))
    return Reply("Your ZIP is ready: use the download box on the right.", zip_path=str(path))


@guarded
@needs_files(False)
def show_failed(session):
    if not session.certs:
        return Reply("Nothing has been generated yet.")
    failed = session.failed()
    if not failed:
        return Reply("No failures: every certificate was generated.")
    lines = [f"- {c['name']}: {c['error'] or c['status']}" for c in failed]
    return Reply("These certificates failed:\n" + "\n".join(lines)
                 + "\nSay **regenerate failed** to try them again.")


@guarded
@needs_files(False)
def status(session):
    options = (f"Format: {session.fmt.upper()}, engine: {session.engine}, "
               f"email test mode: {'on' if session.test_mode else 'OFF'}.")
    if not session.certs:
        return Reply(f"Nothing has been generated yet. {options}")
    text = (f"{len(session.generated())} generated, {len(session.failed())} failed. {options}")
    if session.emails:
        counts = mailer.summarize(session.emails)
        text += (f" Last email run: {counts['sent']} sent, {counts['failed']} failed, "
                 f"{counts['skipped']} skipped.")
    return Reply(text, table=session.table())


# ------------------------------------------------------------------------ email
def _email_text(outcomes, test_mode):
    counts = mailer.summarize(outcomes)
    head = "TEST MODE: sent to your own address. " if test_mode else ""
    lines = [f"{head}Email: **{counts['sent']} sent, {counts['failed']} failed, "
             f"{counts['skipped']} skipped**."]
    for o in outcomes:
        if o.status != "sent":
            lines.append(f"- {o.status.capitalize()}: {o.name}: {o.error}")
    if counts["failed"]:
        lines.append("Say **resend failed** to try those again.")
    if test_mode:
        lines.append("Untick *Email test mode* to email everyone.")
    return "\n".join(lines)


def _send(session, only=None):
    settings = mailer.MailSettings.from_env()
    outcomes = mailer.send_certificates(
        list(session.certs.values()), settings, session.subject, session.body,
        test_mode=session.test_mode, only=only,
    )
    session.emails = outcomes
    if session.last is not None:
        mailer.write_email_log(session.last.job.root / "email_log.csv", outcomes)
    return Reply(_email_text(outcomes, session.test_mode))


@guarded
@needs_files(False)
def send_email(session, confirmed=False):
    if not session.generated():
        return Reply("Generate the certificates first, then ask me to send emails.")
    if not mailer.MailSettings.from_env().configured:
        return Reply("Email is not set up yet. Put SMTP_USER and SMTP_PASS (a Gmail App "
                     "Password) in your .env file and restart the app.")
    if session.test_mode or confirmed:
        session.pending = None
        return _send(session)
    ready = [c for c in session.generated() if EMAIL_RE.match(c["email"] or "")]
    session.pending = "send_email"
    return Reply(
        f"Email test mode is OFF. I am about to email **{len(ready)} people** for real "
        f"({len(session.generated()) - len(ready)} have no valid address and will be skipped). "
        "This cannot be undone. Type **confirm** to send, or **cancel**."
    )


@guarded
@needs_files(False)
def resend_failed(session):
    failed = [o.file_base for o in session.emails if o.status == "failed"]
    if not failed:
        return Reply("No emails have failed, so there is nothing to resend.")
    session.pending = None
    return _send(session, only=failed)
