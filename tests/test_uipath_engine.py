import json
import os
import subprocess

import pytest

from autocertify.core.engines import EngineError, PythonEngine, UiPathEngine
from autocertify.core.engines.fallback import FallbackEngine
from autocertify.core.engines.uipath_engine import find_package, find_robot
from autocertify.core.pipeline import run_job


def uipath(robot_files, runner, **options):
    exe, packages = robot_files
    return UiPathEngine(robot_exe=exe, packages_dir=packages, runner=runner, **options)


def run(tmp_path, samples, engine, template="template_basic.docx", **options):
    return run_job(samples / template, samples / "participants_clean.csv",
                   jobs_dir=tmp_path / "jobs", engine=engine, **options)


def test_the_robot_gets_the_job_folder_and_nothing_else(tmp_path, samples, robot_files, make_robot):
    robot = make_robot()
    result = run(tmp_path, samples, uipath(robot_files, robot))
    command = robot.commands[0]
    assert command[1:3] == ["execute", "--file"]
    assert command[3].endswith("AutoCertifyEngine.1.0.0.nupkg")
    arguments = json.loads(command[command.index("--input") + 1])
    assert arguments == {"in_JobFolder": result.job.root.as_posix(), "in_Prefilled": False}


def test_a_full_job_through_the_robot(tmp_path, samples, robot_files, make_robot):
    result = run(tmp_path, samples, uipath(robot_files, make_robot()))
    assert len(result.generated) == 5 and not result.failed
    assert "UiPath robot" in result.engine_used
    assert result.zip_path.exists()


def test_prefill_lets_python_fill_the_templates_first(tmp_path, samples, robot_files, make_robot):
    robot = make_robot()
    result = run(tmp_path, samples, uipath(robot_files, robot, prefill=True))
    assert (result.job.work_dir / "Priya_Nair.docx").exists()
    arguments = json.loads(robot.commands[0][robot.commands[0].index("--input") + 1])
    assert arguments["in_Prefilled"] is True


def test_without_prefill_the_work_folder_is_left_to_the_robot(tmp_path, samples, robot_files,
                                                                make_robot):
    result = run(tmp_path, samples, uipath(robot_files, make_robot()))
    assert list(result.job.work_dir.iterdir()) == []


def test_one_person_failing_in_the_robot(tmp_path, samples, robot_files, make_robot):
    result = run(tmp_path, samples, uipath(robot_files, make_robot(fail_for={"Priya_Nair"})))
    assert len(result.generated) == 4
    assert result.failed[0]["error"] == "fake robot failure"


def test_a_robot_that_writes_no_status_file_is_an_engine_error(tmp_path, samples, robot_files,
                                                                make_robot):
    engine = uipath(robot_files, make_robot(write_status=False, returncode=1))
    with pytest.raises(EngineError, match="exit code 1"):
        run(tmp_path, samples, engine)


def test_a_robot_that_takes_too_long(tmp_path, samples, robot_files, make_robot):
    slow = make_robot(raises=subprocess.TimeoutExpired("UiRobot", 1))
    with pytest.raises(EngineError, match="did not finish"):
        run(tmp_path, samples, uipath(robot_files, slow))


def test_robot_not_installed(tmp_path, samples, make_robot, monkeypatch):
    monkeypatch.setenv("UIROBOT_EXE", str(tmp_path / "missing.exe"))
    engine = UiPathEngine(packages_dir=tmp_path, runner=make_robot())
    with pytest.raises(EngineError, match="UIROBOT_EXE"):
        run(tmp_path, samples, engine)


def test_package_not_published(tmp_path, samples, robot_files, make_robot):
    exe, _ = robot_files
    empty = tmp_path / "empty"
    empty.mkdir()
    engine = UiPathEngine(robot_exe=exe, packages_dir=empty, runner=make_robot())
    with pytest.raises(EngineError, match="Publish"):
        run(tmp_path, samples, engine)


def test_the_newest_package_is_used(tmp_path):
    older = tmp_path / "AutoCertifyEngine.1.0.0.nupkg"
    newer = tmp_path / "AutoCertifyEngine.1.0.1.nupkg"
    older.write_text("")
    newer.write_text("")
    os.utime(older, (1, 1))  # make the first one look very old
    assert find_package(tmp_path) == newer


def test_find_robot_uses_the_override_and_otherwise_the_newest_install(tmp_path, monkeypatch):
    exe = tmp_path / "UiRobot.exe"
    exe.write_text("")
    monkeypatch.setenv("UIROBOT_EXE", str(exe))
    assert find_robot() == str(exe)

    monkeypatch.delenv("UIROBOT_EXE")
    root = tmp_path / "UiPathPlatform" / "Robot"
    for version, age in (("26.1", 100), ("27.0", 200)):
        folder = root / version
        folder.mkdir(parents=True)
        (folder / "UiRobot.exe").write_text("")
        os.utime(folder / "UiRobot.exe", (age, age))
    monkeypatch.setenv("ProgramFiles", str(tmp_path))
    monkeypatch.delenv("ProgramFiles(x86)", raising=False)
    monkeypatch.delenv("LOCALAPPDATA", raising=False)
    assert find_robot().endswith(str(root / "27.0" / "UiRobot.exe"))


def test_both_engines_give_the_same_answers(tmp_path, samples, robot_files, make_robot,
                                             make_converter):
    """The contract test: swap the engine, get the same results."""
    python = run(tmp_path / "a", samples, PythonEngine(converter=make_converter()))
    robot = run(tmp_path / "b", samples, uipath(robot_files, make_robot()))

    def summary(result):
        return [(r["file_base"], r["name"], r["status"]) for r in result.results]

    assert summary(python) == summary(robot)


def test_fallback_uses_the_backup_when_the_robot_cannot_run(tmp_path, samples, robot_files,
                                                            make_robot, make_converter):
    broken_robot = uipath(robot_files, make_robot(write_status=False))
    engine = FallbackEngine(broken_robot, PythonEngine(converter=make_converter()))
    result = run(tmp_path, samples, engine)
    assert len(result.generated) == 5
    assert "fallback" in result.engine_used
