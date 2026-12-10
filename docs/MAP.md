# Where to change things

| I want to... | Edit this |
|---|---|
| Add a validation rule | `core/participants.py`: write a `check_*` function, add to `RULES` |
| Change how names become file names | `safe_filename` in `core/participants.py` |
| Support a new template type | new class in `core/templates/`, register in `core/templates/__init__.py` |
| Change how long names shrink (pptx) | `SHRINK_AFTER`, `MIN_SCALE` in `core/templates/pptx_template.py` |
| Add a PDF converter | new class in `core/converters/`, add to `all_converters()` |
| Add an output format | `FORMATS` in `core/pipeline.py`, `finalize()` in `core/outputs.py` |
| Change the job folder layout | `core/jobs.py` (and the docstring at the top) |
| Add a command-line option | `build_parser()` in `cli.py` |
| Add an engine (e.g. UiPath) | new class in `core/engines/`, add to `ENGINES` |
| Change what the robot does | `uipath/AutoCertifyEngine/` in UiPath Studio, then re-publish; rules are in `uipath/README.md` |
| Change how the robot is started | `UiPathEngine.run` in `core/engines/uipath_engine.py` |
| Change which PDFs are refused | `name_placeholder_left` in `core/outputs.py` |
| Change the webpage | `src/autocertify/app.py` |

## The job folder contract
See the docstring at the top of `core/jobs.py`.
Engines read `input/`, write `output/pdf/` and `output/engine_status.csv`.
