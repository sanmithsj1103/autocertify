"""Day 1 experiment: start a UiPath robot from Python and read what it wrote."""

import json
import os
import subprocess
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

HERE = Path(__file__).parent
PACKAGES = HERE / "packages"
OUT = HERE / "out"


def newest_package(name):
    found = sorted(PACKAGES.glob(f"{name}.*.nupkg"), key=lambda p: p.stat().st_mtime)
    if not found:
        raise FileNotFoundError(f"No {name}.*.nupkg in {PACKAGES}. Publish from Studio first.")
    return found[-1]


def run_robot(package, args, timeout=300):
    exe = os.getenv("UIROBOT_EXE", "")
    if not Path(exe).is_file():
        raise FileNotFoundError(f"UiRobot.exe not found at '{exe}'. Set UIROBOT_EXE in .env")
    cmd = [exe, "execute", "--file", str(package), "--input", json.dumps(args)]
    print("Running:", " ".join(cmd))
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def main():
    OUT.mkdir(exist_ok=True)
    target = OUT / "hello_from_robot.txt"
    if target.exists():
        target.unlink()

    result = run_robot(
        newest_package("HelloRobot"),
        {"in_Name": "Python", "in_OutputFolder": OUT.as_posix()},
    )
    print("exit code:", result.returncode)
    if result.stdout:
        print("robot said:", result.stdout)
    if result.stderr:
        print("robot errors:", result.stderr)

    if target.exists():
        print("File written by the robot:", target.read_text(encoding="utf-8"))
    else:
        print("The robot did not create the file. Check the messages above.")


if __name__ == "__main__":
    main()
