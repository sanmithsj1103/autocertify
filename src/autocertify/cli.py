"""Command-line entry point for AutoCertify."""

import argparse
import logging

from dotenv import load_dotenv

from autocertify import __version__
from autocertify.core.converters import CHOICES, ConverterUnavailable
from autocertify.core.engines import ENGINES, EngineError, get_engine
from autocertify.core.pipeline import FORMATS, ValidationFailed, run_job


def build_parser():
    parser = argparse.ArgumentParser(
        prog="autocertify",
        description="Chatbot-driven bulk certificate generator.",
    )
    parser.add_argument("--version", action="version", version=f"autocertify {__version__}")
    parser.add_argument("-v", "--verbose", action="store_true", help="show detailed progress")
    commands = parser.add_subparsers(dest="command")

    gen = commands.add_parser("generate", help="create certificates from a template and a list")
    gen.add_argument("--template", required=True, help="a .docx or .pptx template")
    gen.add_argument("--participants", required=True, help="a .csv or .xlsx list")
    gen.add_argument("--format", choices=FORMATS, default="pdf", help="output format")
    gen.add_argument("--engine", choices=sorted(ENGINES), default="python")
    gen.add_argument("--converter", choices=CHOICES, default="auto", help="program that makes PDFs")
    gen.add_argument("--uipath-prefill", action="store_true",
                     help="UiPath engine: let Python fill the templates; the robot only makes PDFs")
    gen.add_argument("--image-settings", help="JSON file: where the name goes on a picture")
    gen.add_argument("--jobs-dir", default="jobs", help="where job folders are created")
    gen.add_argument("--dry-run", action="store_true", help="make one sample and a preview image")

    doctor = commands.add_parser("doctor", help="check what this computer can do")
    doctor.add_argument("--jobs-dir", default="jobs")

    run = commands.add_parser("run", help="open the web interface")
    run.add_argument("--port", type=int, default=7860)
    run.add_argument("--jobs-dir", default="jobs")
    run.add_argument("--no-browser", action="store_true", help="do not open the browser")
    return parser


def print_issues(issues):
    for issue in issues:
        where = f"row {issue.row}" if issue.row else "file"
        print(f"  [{issue.level.upper()}] {where}: {issue.message}")


def engine_options(args):
    """Each engine understands different options."""
    if args.engine == "python":
        return {"prefer": args.converter}
    if args.engine == "uipath":
        return {"prefill": args.uipath_prefill}
    return {}


def cmd_generate(args):
    try:
        engine = get_engine(args.engine, **engine_options(args))
        result = run_job(
            args.template, args.participants, jobs_dir=args.jobs_dir, fmt=args.format,
            engine=engine, dry_run=args.dry_run, image_settings=args.image_settings,
        )
    except ValidationFailed as error:
        print("Cannot continue. Please fix these problems:")
        print_issues(error.issues)
        return 1
    except (ConverterUnavailable, EngineError, ValueError, FileNotFoundError) as error:
        print(f"Error: {error}")
        return 1

    if result.issues:
        print("Notes about your data:")
        print_issues(result.issues)
    print(f"\n{result.engine_used}")
    print(f"Generated: {len(result.generated)}   Failed: {len(result.failed)}")
    for item in result.failed:
        print(f"  FAILED {item['name']}: {item['error']}")
    print(f"Job folder: {result.job.root}")
    if result.preview:
        print(f"Preview:    {result.preview}")
    if result.zip_path:
        print(f"ZIP:        {result.zip_path}")
    return 0 if not result.failed else 1


def cmd_doctor(args):
    from autocertify.core.doctor import FAIL, OK, run_checks

    labels = {OK: " OK ", "warn": "WARN", FAIL: "FAIL"}
    checks = run_checks(args.jobs_dir)
    for check in checks:
        print(f"[{labels[check.status]}] {check.name}: {check.detail}")
        if check.hint and check.status != OK:
            print(f"        -> {check.hint}")
    failed = [c for c in checks if c.status == FAIL]
    print("\nEverything required is in place." if not failed
          else f"\n{len(failed)} problem(s) to fix.")
    return 1 if failed else 0


def cmd_run(args):
    from autocertify.app import launch  # imported here because gradio is slow to load

    launch(port=args.port, open_browser=not args.no_browser, jobs_dir=args.jobs_dir)
    return 0


def main(argv=None):
    load_dotenv()  # reads the .env file in the current folder, if there is one
    parser = build_parser()
    args = parser.parse_args(argv)
    # The console handler decides what is shown. (The job's log.txt always gets everything.)
    console = logging.StreamHandler()
    console.setLevel(logging.INFO if args.verbose else logging.WARNING)
    console.setFormatter(logging.Formatter("%(levelname)s %(name)s: %(message)s"))
    logging.basicConfig(level=logging.WARNING, handlers=[console], force=True)
    if args.command == "generate":
        return cmd_generate(args)
    if args.command == "run":
        return cmd_run(args)
    if args.command == "doctor":
        return cmd_doctor(args)
    print("AutoCertify: try 'autocertify run' (web app), 'autocertify doctor' or "
          "'autocertify generate --help'.")
    return 0
