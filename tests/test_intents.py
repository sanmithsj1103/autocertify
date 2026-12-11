import json

import pytest

from autocertify.chat.intents import UNKNOWN, GeminiParser, parse_command, parse_keywords


@pytest.mark.parametrize(
    "text, action",
    [
        ("help", "help"), ("what can you do?", "help"),
        ("validate", "validate"), ("check my file", "validate"),
        ("dry run", "dry_run"), ("show me a preview", "dry_run"), ("try one", "dry_run"),
        ("generate", "generate"), ("generate as png", "generate"),
        ("make the certificates", "generate"), ("create all", "generate"),
        ("download zip", "download_zip"), ("send email", "send_email"),
        ("email everyone", "send_email"),
        ("resend to the failed ones", "resend_failed"), ("send again to failed", "resend_failed"),
        ("show failed", "show_failed"), ("which ones failed?", "show_failed"),
        ("regenerate failed", "regenerate_failed"), ("retry the failed ones", "regenerate_failed"),
        ("status", "status"), ("how many are done", "status"),
        ("use png", "set_options"), ("switch to uipath", "set_options"),
        ("confirm", "confirm"), ("yes", "confirm"), ("cancel", "cancel"), ("no", "cancel"),
    ],
)
def test_usual_commands(text, action):
    assert parse_keywords(text).action == action


def test_choices_inside_the_sentence_are_picked_up():
    intent = parse_keywords("make the certificates as jpeg using the robot")
    assert (intent.action, intent.fmt, intent.engine) == ("generate", "jpg", "uipath")


def test_names_for_regenerate():
    assert parse_keywords("regenerate for Priya and Rahul").names == ("Priya", "Rahul")
    assert parse_keywords("redo Priya Nair, please").names == ("Priya Nair",)
    assert parse_keywords("regenerate for 'Rohan D'Souza'").names == ("Rohan D'Souza",)


@pytest.mark.parametrize("text", ["", "   ", "blah blah", "make me a sandwich", "run"])
def test_nonsense_is_not_guessed(text):
    assert parse_keywords(text) is None
    assert parse_command(text) == UNKNOWN


# ---- the language model: only ever allowed to choose from the fixed list ------------------
class FakeResponse:
    def __init__(self, answer, fail=False):
        self.answer, self.fail = answer, fail

    def raise_for_status(self):
        if self.fail:
            raise RuntimeError("HTTP 500")

    def json(self):
        return {"candidates": [{"content": {"parts": [{"text": self.answer}]}}]}


def gemini(answer, fail=False, calls=None):
    def post(url, headers, json, timeout):
        if calls is not None:
            calls.append((url, headers, json))
        return FakeResponse(answer if isinstance(answer, str) else __import__("json").dumps(answer),
                            fail)

    return GeminiParser("secret-key", post=post)


def test_the_model_is_only_asked_when_keywords_fail():
    calls = []
    llm = gemini({"action": "status"}, calls=calls)
    assert parse_command("how many are done", llm).source == "keywords"
    assert calls == []
    intent = parse_command("could you tell me where we stand", llm)
    assert (intent.action, intent.source) == ("status", "llm") and len(calls) == 1


def test_the_key_goes_in_a_header_not_in_the_web_address():
    calls = []
    gemini({"action": "help"}, calls=calls).parse("whatever")
    url, headers, _ = calls[0]
    assert "secret-key" not in url and headers["x-goog-api-key"] == "secret-key"


def test_the_model_sees_only_the_typed_sentence():
    calls = []
    gemini({"action": "help"}, calls=calls).parse("hello there")
    prompt = json.dumps(calls[0][2])
    assert "hello there" in prompt and ".csv" not in prompt


@pytest.mark.parametrize(
    "answer",
    [
        {"action": "delete_everything"},  # not on the list
        {"action": "__import__('os').system('x')"},
        ["generate"],
        "this is not json",
        {"fmt": "png"},
    ],
)
def test_anything_off_the_list_is_thrown_away(answer):
    assert gemini(answer).parse("x") is None
    assert parse_command("zzz qqq", gemini(answer)) == UNKNOWN


def test_a_failing_model_means_no_answer():
    assert gemini({"action": "help"}, fail=True).parse("x") is None


def test_the_models_choices_are_cleaned():
    intent = gemini({"action": "regenerate", "fmt": "GIF", "engine": "UiPath",
                     "names": ["Priya", "", "x" * 300]}).parse("x")
    assert intent.fmt is None and intent.engine == "uipath"
    assert intent.names[0] == "Priya" and len(intent.names[1]) == 80


def test_from_env(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert GeminiParser.from_env() is None
    monkeypatch.setenv("GEMINI_API_KEY", "abc")
    assert GeminiParser.from_env().api_key == "abc"
