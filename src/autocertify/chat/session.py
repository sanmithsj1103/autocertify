"""What the chat remembers between messages."""

from dataclasses import dataclass, field

from autocertify.core.mailer import DEFAULT_BODY, DEFAULT_SUBJECT
from autocertify.core.templates.image_template import ImageSettings


@dataclass
class Reply:
    """What the chat sends back: a message, and optionally things to show."""

    text: str
    preview: str | None = None
    table: list | None = None
    zip_path: str | None = None


@dataclass
class Session:
    template: str | None = None
    participants: str | None = None
    fmt: str = "pdf"
    engine: str = "python"
    prefill: bool = False
    fallback: bool = True
    look: ImageSettings = field(default_factory=ImageSettings)  # where the name goes (pictures)
    test_mode: bool = True  # email: send a couple of certificates to yourself only
    subject: str = DEFAULT_SUBJECT
    body: str = DEFAULT_BODY
    jobs_dir: str = "jobs"
    certs: dict = field(default_factory=dict)  # file_base -> latest result for that person
    last: object = None  # the most recent JobResult
    emails: list = field(default_factory=list)  # the most recent EmailResult list
    pending: str | None = None  # an action waiting for the user to type "confirm"

    def table(self):
        return [[c["name"], c["status"], c["error"]] for c in self.certs.values()]

    def failed(self):
        return [c for c in self.certs.values() if c["status"] != "generated"]

    def generated(self):
        return [c for c in self.certs.values() if c["status"] == "generated"]
