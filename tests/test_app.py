from types import SimpleNamespace

import pytest

from autocertify import app
from autocertify.cli import build_parser, main
from autocertify.core.engines import FallbackEngine, PythonEngine, UiPathEngine

LOOK = (50, 50, 44, "#1F3864", True, "Calibri")  # x%, y%, size, colour, bold, font


@pytest.fixture
def fast_engine(monkeypatch, tmp_path, make_converter):
    """Use a fake converter, and keep job folders inside the test's temp folder."""
    monkeypatch.chdir(tmp_path)
    fake = PythonEngine(converter=make_converter())
    monkeypatch.setattr(app, "make_engine", lambda *a, **k: fake)


def last(history):
    return history[-1]["content"]


def test_the_page_can_be_built():
    assert app.build_app() is not None


def test_make_engine_picks_the_right_engine():
    assert isinstance(app.make_engine("Python"), PythonEngine)
    assert isinstance(app.make_engine("UiPath", fallback=False), UiPathEngine)
    assert isinstance(app.make_engine("UiPath", fallback=True), FallbackEngine)


def test_missing_files_get_a_helpful_message(samples):
    assert "template" in last(app.on_validate(None, None, *LOOK, []))
    template = str(samples / "template_basic.docx")
    assert "participant" in last(app.on_validate(template, None, *LOOK, []))


def test_validate_reports_the_messy_file(samples):
    history = app.on_validate(str(samples / "template_basic.docx"),
                              str(samples / "participants_with_issues.csv"), *LOOK, [])
    assert "1 error(s)" in last(history) and "row 4" in last(history)


def test_a_template_without_the_name_placeholder_is_explained(tmp_path, samples):
    from docx import Document

    empty = tmp_path / "empty.docx"
    Document().save(empty)
    history = app.on_validate(str(empty), str(samples / "participants_clean.csv"), *LOOK, [])
    assert "can't continue" in last(history)


def test_dry_run_returns_a_preview(fast_engine, samples):
    history, preview, table, zip_file = app.on_dry_run(
        str(samples / "template_basic.docx"), str(samples / "participants_clean.csv"),
        "PDF", "Python", False, True, *LOOK, [])
    assert "Dry run: **1 generated, 0 failed**" in last(history)
    assert preview and preview.endswith("preview.png")
    assert len(table) == 1 and zip_file is None


def test_generate_returns_a_zip_a_table_and_a_preview(fast_engine, samples):
    history, preview, table, zip_file = app.on_generate(
        str(samples / "template_basic.pptx"), str(samples / "participants_clean.csv"),
        "PNG", "Python", False, True, *LOOK, [])
    assert "5 generated, 0 failed" in last(history)
    assert zip_file.endswith("certificates.zip") and preview
    assert [row[1] for row in table] == ["generated"] * 5


def test_a_picture_template_through_the_app(fast_engine, samples):
    history, preview, table, zip_file = app.on_generate(
        str(samples / "template_image.png"), str(samples / "participants_clean.csv"),
        "PDF", "Python", False, True, *LOOK, [])
    assert "5 generated" in last(history)


def test_problems_become_chat_messages_not_crashes(samples):
    history, preview, table, zip_file = app.on_generate(
        str(samples / "template_basic.docx"), str(samples / "participants_clean.csv"),
        "PDF", "UiPath", False, False, *LOOK, [])  # UiPath, no fallback, no robot installed here
    assert "didn't work" in last(history) or "went wrong" in last(history)
    assert zip_file is None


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
