# Where to change things

| I want to... | Edit this |
|---|---|
| Add or change a validation rule | `core/participants.py`: write a `check_*` function, add it to `RULES` |
| Change how names become file names | `safe_filename` in `core/participants.py` |
| Accept more column names (e.g. "Attendee") | `COLUMN_ALIASES` in `core/participants.py` |
| Support a new template type | New class in `core/templates/`, register in `core/templates/__init__.py` |
| Change how long names shrink (pptx) | `SHRINK_AFTER`, `MIN_SCALE` in `core/templates/pptx_template.py` |
| Change picture-template behaviour | `core/templates/image_template.py` |
| Add a PDF converter | New class in `core/converters/`, add to `all_converters()` |
| Add an output format | `FORMATS` in `core/pipeline.py`, `finalize()` in `core/outputs.py` |
| Change the job folder layout | `core/jobs.py` (and the docstring at the top) |
| Change what happens in a whole run | `run_job()` in `core/pipeline.py` |
| Add an engine | New class in `core/engines/`, add to `ENGINES` |
| Change how the UiPath robot is started | `UiPathEngine.run` in `core/engines/uipath_engine.py` |
| Change what the robot does | `uipath/AutoCertifyEngine/` in UiPath Studio; rules in `uipath/README.md` |
| Change which PDFs are refused | `name_placeholder_left` in `core/outputs.py` |
| Change how email is sent | `core/mailer.py` |
| Add or change a chat command | words in `chat/intents.py`, behaviour in `chat/actions.py`, routing in `chat/commands.py` |
| Change the free-text (Gemini) prompt | `GeminiParser.prompt` in `chat/intents.py` |
| Change the web page | `app.py` (layout and event wiring only) |
| Add a command-line option | `build_parser()` in `cli.py` |
| Change what `doctor` checks | `core/doctor.py` |
| Change the text of messages | `core/reporting.py` (results), `chat/actions.py` (chat replies) |

## The job folder contract

See the docstring at the top of `core/jobs.py`. Engines read `input/`, write `output/pdf/` and
`output/engine_status.csv`. AutoCertify checks the files and writes `status.csv`.

## Rules the code follows

- Never trust an engine's "ok": check the file exists.
- A missing report counts as a failure.
- Core code never prints and never reads `.env`; the command line and web app do.
- Messages for users come from `reporting.py` and the chat actions, not from deep inside the core.
