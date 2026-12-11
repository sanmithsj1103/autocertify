"""From a typed sentence to a Reply."""

from . import actions
from .intents import parse_command
from .session import Reply

UNKNOWN_TEXT = "Sorry, I didn't understand that. Type **help** to see what I can do."


def handle(session, text, llm=None):
    """Understand one message, do what it asks, and return the Reply."""
    intent = parse_command(text, llm)
    return dispatch(session, intent, had_llm=llm is not None)


def dispatch(session, intent, had_llm=False):
    # Choices made in the sentence ("as png", "using uipath") stick for later messages.
    if intent.fmt:
        session.fmt = intent.fmt
    if intent.engine:
        session.engine = intent.engine

    action = intent.action
    # A pending question is only answered by "confirm"; anything else drops it, to be safe.
    if action == "confirm":
        if session.pending == "send_email":
            return actions.send_email(session, confirmed=True)
        return Reply("There is nothing waiting for confirmation.")
    if action == "cancel":
        had_pending, session.pending = session.pending, None
        return Reply("Okay, cancelled." if had_pending else "Okay. Nothing was pending.")
    session.pending = None

    if action == "help":
        return Reply(actions.HELP)
    if action == "set_options":
        return Reply(f"Okay. Format: **{session.fmt.upper()}**, engine: **{session.engine}**.")
    table = {
        "validate": actions.validate,
        "dry_run": actions.dry_run,
        "generate": actions.generate,
        "regenerate_failed": actions.regenerate_failed,
        "download_zip": actions.download_zip,
        "show_failed": actions.show_failed,
        "status": actions.status,
        "send_email": actions.send_email,
        "resend_failed": actions.resend_failed,
    }
    if action == "regenerate":
        return actions.regenerate(session, intent.names)
    if action in table:
        return table[action](session)
    hint = "" if had_llm else " (Free-text commands need a GEMINI_API_KEY in your .env.)"
    return Reply(UNKNOWN_TEXT + hint)
