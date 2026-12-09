import pytest

from autocertify.cli import main


@pytest.fixture
def fake_office(monkeypatch, make_converter):
    monkeypatch.setattr(
        "autocertify.core.engines.python_engine.pick_converter",
        lambda suffix, prefer="auto": make_converter(),
    )


def generate_args(samples, tmp_path, *extra, people="participants_clean.csv"):
    return ["generate", "--template", str(samples / "template_basic.docx"),
            "--participants", str(samples / people), "--jobs-dir", str(tmp_path), *extra]


def test_generate_success(samples, tmp_path, fake_office, capsys):
    assert main(generate_args(samples, tmp_path)) == 0
    assert "Generated: 5   Failed: 0" in capsys.readouterr().out


def test_dry_run_prints_the_preview_path(samples, tmp_path, fake_office, capsys):
    assert main(generate_args(samples, tmp_path, "--dry-run")) == 0
    assert "preview.png" in capsys.readouterr().out


def test_validation_problem_gives_exit_code_1(samples, tmp_path, fake_office, capsys):
    bad = tmp_path / "bad.csv"
    bad.write_text("Email\na@x.com\n", encoding="utf-8")
    args = ["generate", "--template", str(samples / "template_basic.docx"),
            "--participants", str(bad), "--jobs-dir", str(tmp_path)]
    assert main(args) == 1
    assert "No Name column" in capsys.readouterr().out


def test_missing_file_gives_a_friendly_error(samples, tmp_path, fake_office, capsys):
    args = ["generate", "--template", str(tmp_path / "nope.docx"),
            "--participants", str(samples / "participants_clean.csv")]
    assert main(args) == 1
    assert "Error:" in capsys.readouterr().out


def test_version_flag(capsys):
    with pytest.raises(SystemExit) as stop:
        main(["--version"])
    assert stop.value.code == 0
    assert "autocertify" in capsys.readouterr().out


def test_uipath_engine_without_a_robot_is_a_friendly_error(samples, tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("UIROBOT_EXE", str(tmp_path / "missing.exe"))
    assert main(generate_args(samples, tmp_path, "--engine", "uipath")) == 1
    assert "UIROBOT_EXE" in capsys.readouterr().out
