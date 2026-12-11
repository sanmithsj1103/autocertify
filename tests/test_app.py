from types import SimpleNamespace

import pytest

from autocertify import app
from autocertify.chat import actions
from autocertify.chat.session import Session
from autocertify.cli import build_parser, main
from autocertify.core.engines import PythonEngine

LOOK = (50, 50, 44, "#1F3864", True, "Calibri")  # x%, y%, size, colour, bold, font


def screen(template, participants, fmt="PDF", engine="Python", test_mode=True):
    """The values of the controls on the page, in the order the app expects them."""
    return (str(template), str(participants), fmt, engine, False, True, test_mode,
            "Your certificate", "Dear {name}", *LOOK)


@pytest.fixture
def fast_engine(monkeypatch, tmp_path, make_converter):
    monkeypatch.chdir(tmp_path)
    fake = PythonEngine(converter=make_converter())
    monkeypatch.setattr(actions, "make_engine", lambda *a, **k: fake)


def test_the_page_can_be_built():
    assert app.build_app() is not None


def test_a_message_gets_a_reply_and_the_chat_can_change_the_controls(fast_engine, samples):
    values = screen(samples / "template_basic.docx", samples / "participants_clean.csv")
    history, session, preview, table, zip_file, fmt, engine, cleared = app.respond(
        "generate as png", [], Session(), *values)
    assert [m["role"] for m in history] == ["user", "assistant"]
    assert "5 generated, 0 failed" in history[-1]["content"]
    assert (fmt, engine, cleared) == ("PNG", "Python", "")  # the PNG radio button follows the chat
    assert zip_file.endswith("certificates.zip") and len(table) == 5


def test_an_empty_message_changes_nothing(samples):
    values = screen(samples / "template_basic.docx", samples / "participants_clean.csv")
    result = app.respond("   ", [{"role": "user", "content": "x"}], Session(), *values)
    assert result[0] == [{"role": "user", "content": "x"}]


def test_the_session_remembers_between_messages(fast_engine, samples):
    values = screen(samples / "template_basic.docx", samples / "participants_clean.csv")
    history, session, *_ = app.respond("generate", [], Session(), *values)
    history, session, *_ = app.respond("status", history, session, *values)
    assert "5 generated, 0 failed" in history[-1]["content"]
    assert len(history) == 4


def test_a_picture_template_through_the_app(fast_engine, samples):
    values = screen(samples / "template_image.png", samples / "participants_clean.csv")
    history, *_ = app.respond("generate", [], Session(), *values)
    assert "5 generated" in history[-1]["content"]


def test_clicking_the_picture_sets_the_position_as_percentages(samples):
    click = SimpleNamespace(index=[1000, 707])  # the sample picture is 2000 x 1414
    picture = str(samples / "template_image.png")
    x, y, shown = app.on_click(picture, 44, "#1F3864", True, "Calibri", click)
    assert (x, y) == (50.0, 50.0)
    assert shown.size == (2000, 1414)


def test_the_picture_tools_only_appear_for_pictures(samples):
    show_for_picture, _ = app.on_template_change(str(samples / "template_image.png"))
    show_for_word, _ = app.on_template_change(str(samples / "template_basic.docx"))
    assert show_for_picture["visible"] is True and show_for_word["visible"] is False


def test_the_run_command_exists():
    args = build_parser().parse_args(["run", "--port", "9000", "--no-browser"])
    assert (args.command, args.port, args.no_browser) == ("run", 9000, True)


def test_cli_accepts_image_settings(samples, tmp_path, monkeypatch, make_converter, capsys):
    monkeypatch.setattr("autocertify.core.engines.python_engine.pick_converter",
                        lambda suffix, prefer="auto": make_converter())
    code = main(["generate", "--template", str(samples / "template_image.png"),
                 "--participants", str(samples / "participants_clean.csv"),
                 "--image-settings", str(samples / "image_settings.json"),
                 "--jobs-dir", str(tmp_path)])
    assert code == 0 and "Generated: 5" in capsys.readouterr().out
