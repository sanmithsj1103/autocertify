# AutoCertify notes

## Day 1
- `pyproject.toml`: describes the package, dependencies and the `autocertify` command.
- `src/autocertify/cli.py`: command-line entry point.
- `.github/workflows/ci.yml`: runs tests on every push and pull request.
- `scratch/day1/run_robot.py`: starts a UiPath package with UiRobot.exe and checks the file it wrote.


## Day 2
- `core/participants.py`: load_participants (CSV/Excel -> clean text table), validate_participants
  (runs RULES, returns Issue objects), safe_filename, prepare_rows (unique file names).
- `core/templates/base.py`: placeholder regex helpers and the Template blueprint.
- `core/templates/docx_template.py`: fills {{PLACEHOLDERS}} in Word files, even when Word splits them.
- `core/templates/__init__.py`: load_template() picks the class from the file extension.
- To add a validation rule: write a check_* function and add it to RULES.
- Row numbers: spreadsheet row = pandas index + 2 (header is row 1).


## Day 3
- `core/jobs.py`: Job folder layout (the contract) + create_job, engine status files, job_logging.
- `core/converters/`: Word, PowerPoint (COM) and LibreOffice -> PDF. `pick_converter` chooses.
- `core/templates/pptx_template.py`: pptx fill (runs, tables, groups) + shrink rule for long names.
- `core/outputs.py`: PDF->PNG (pypdfium2), finalize (verifies files), status.csv, ZIP.
- `core/engines/`: Engine blueprint, PythonEngine, ENGINES registry.
- `core/pipeline.py`: run_job() - the one function the CLI and (later) UI call.
- `cli.py`: `autocertify generate ...`
- Contract change from the plan: engine writes output/engine_status.csv; AutoCertify writes status.csv.
- Rule: never trust an engine's "ok" without checking the file; no report = failure.
- Logging: logger level decides what is recorded; each handler's level decides what is shown.


## Day 4
- `core/engines/common.py`: fill_templates shared by both engines (refactor, tests proved it safe).
- `core/engines/uipath_engine.py`: starts UiRobot.exe with the job folder, then only checks files.
- find_robot(): newest UiRobot.exe, because UiPath updates into new folders. UIROBOT_EXE wins.
- Crash vs failure: no engine_status.csv = EngineError; per-person failures are normal.
- `core/outputs.py`: pdf_placeholders / name_placeholder_left: refuse a PDF that still shows {{NAME}}.
- tests: FakeRobot plays the robot; contract test: both engines give the same answers.
- `uipath/`: AutoCertifyEngine project (Main, ProcessWord, ProcessPowerPoint).
- prefill vs robot fill: (my own summary of the trade-off)
