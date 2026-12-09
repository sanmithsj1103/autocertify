"""The UiPath engine: starts a UiPath robot and lets it do the work.

The robot receives only the path of the job folder (and one yes/no flag). It reads
input/participants.csv, makes one PDF per person in output/pdf/, and writes
output/engine_status.csv. Python never sees inside the robot; it only checks the files.
"""

import glob
import json
import logging
import os
import subprocess
from pathlib import Path

from ..jobs import read_participants
from ..templates import load_template
from .base import Engine, EngineError
from .common import fill_templates

logger = logging.getLogger(__name__)

PROJECT_NAME = "AutoCertifyEngine"  # must match the project name in UiPath Studio

ROBOT_HELP = (
    "Install UiPath Studio / Robot (Community edition is free) and sign in. "
    "If it is installed in an unusual place, set UIROBOT_EXE in your .env file to the full path "
    "of UiRobot.exe."
)
PACKAGE_HELP = (
    f"Publish the '{PROJECT_NAME}' project from UiPath Studio into that folder "
    "(Publish -> Custom -> choose the folder), or set AUTOCERTIFY_UIPATH_PACKAGES to the "
    "folder that holds the .nupkg file."
)


def find_robot():
    """Return the path of UiRobot.exe, or None. UIROBOT_EXE in .env wins when it is set."""
    override = os.getenv("UIROBOT_EXE")
    if override:
        return override if Path(override).is_file() else None
    patterns = []
    for variable in ("ProgramFiles", "ProgramFiles(x86)"):
        base = os.environ.get(variable)
        if base:
            patterns += [
                Path(base) / "UiPathPlatform" / "Robot" / "*" / "UiRobot.exe",
                Path(base) / "UiPath" / "Studio" / "UiRobot.exe",
            ]
    local = os.environ.get("LOCALAPPDATA")
    if local:
        patterns += [
            Path(local) / "Programs" / "UiPathPlatform" / "Robot" / "*" / "UiRobot.exe",
            Path(local) / "Programs" / "UiPath" / "Studio" / "UiRobot.exe",
        ]
    found = [match for pattern in patterns for match in glob.glob(str(pattern))]
    # UiPath updates itself into a new folder, so take the most recently installed copy.
    return max(found, key=os.path.getmtime) if found else None


def find_package(packages_dir=None):
    folder = Path(packages_dir or os.getenv("AUTOCERTIFY_UIPATH_PACKAGES") or "uipath/packages")
    found = sorted(folder.glob(f"{PROJECT_NAME}.*.nupkg"), key=lambda p: p.stat().st_mtime)
    if not found:
        where = folder.resolve()
        raise EngineError(f"No {PROJECT_NAME}.*.nupkg found in '{where}'. {PACKAGE_HELP}")
    return found[-1]


def run_command(command, timeout):
    return subprocess.run(command, capture_output=True, text=True, timeout=timeout)


class UiPathEngine(Engine):
    name = "uipath"

    def __init__(self, robot_exe=None, packages_dir=None, prefill=False, runner=run_command):
        self.robot_exe = robot_exe
        self.packages_dir = packages_dir
        self.prefill = prefill  # True: Python fills the templates, the robot only makes PDFs
        self.runner = runner  # tests pass in a fake robot

    def run(self, job):
        rows = read_participants(job.participants_path)
        robot = self.robot_exe or find_robot()
        if not robot or not Path(robot).is_file():
            raise EngineError(f"UiPath robot (UiRobot.exe) not found. {ROBOT_HELP}")
        package = find_package(self.packages_dir)

        if self.prefill:
            fill_templates(job, rows, load_template(job.template_path))

        arguments = {"in_JobFolder": job.root.as_posix(), "in_Prefilled": self.prefill}
        command = [str(robot), "execute", "--file", str(package), "--input", json.dumps(arguments)]
        timeout = 120 + 20 * len(rows)
        logger.info("UiPath engine: %d rows, package %s, prefill=%s",
                    len(rows), package.name, self.prefill)
        try:
            done = self.runner(command, timeout)
        except subprocess.TimeoutExpired:
            message = f"The UiPath robot did not finish within {timeout} seconds."
            raise EngineError(message) from None
        logger.debug("robot exit code %s\nstdout: %s\nstderr: %s",
                     done.returncode, done.stdout, done.stderr)

        if not job.engine_status_path.exists():
            detail = (done.stderr or done.stdout or "").strip()[-300:]
            raise EngineError(
                f"The UiPath robot finished (exit code {done.returncode}) without writing "
                f"{job.engine_status_path.name}. {detail}"
            )
        if done.returncode != 0:
            logger.warning("The robot exited with code %s but did write a status file",
                           done.returncode)
        return f"UiPath robot ({package.name})"
