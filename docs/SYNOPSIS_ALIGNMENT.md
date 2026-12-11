# Synopsis versus what was built

Use this to update the presentation honestly.

## Objectives

| Synopsis objective | Status | Where / evidence |
|---|---|---|
| 1. A Gradio chatbot, supported by a free LLM, that accepts .docx/.pptx templates and CSV/Excel lists and understands natural-language commands | **Done, plus picture templates.** The LLM (Gemini) is optional; usual commands work without it | `app.py`, `chat/` (`intents.py`, `actions.py`, `commands.py`); tests `test_intents.py`, `test_commands.py`, `test_app.py` |
| 2. Validate participant data (blank rows, duplicates, special characters, long names, invalid emails) before generation | **Done**, plus digits in names, repeated emails, a row limit | `core/participants.py`; `test_participants.py`, `test_hardening.py` |
| 3. A UiPath workflow, triggered through the Orchestrator API, that generates certificates in bulk as PDF or image, with a dry-run preview | **Done, with one change:** the robot is started through the **local UiPath Robot command line**, not the Orchestrator API | `uipath/AutoCertifyEngine`, `core/engines/uipath_engine.py`; contract tests with a fake robot |
| 4. ZIP download or email delivery, with counts of generated and failed certificates | **Done** | `core/outputs.py`, `core/mailer.py`; `test_mailer.py` |

## Differences to explain
- **Orchestrator API, then local robot.** Starting a robot through Orchestrator needs an
  unattended robot and cloud credentials, which were not available on the Community account used.
  The local command line needs neither, keeps everything on one computer, and the design is
  unchanged: the robot only receives a job folder. Orchestrator remains a possible future engine.
- **Natural-language commands.** Usual commands are matched by keywords; a language model is only
  consulted for other sentences and may only choose from a fixed list of actions.
- **Added beyond the synopsis:** picture templates (click to place the name), an engine fallback,
  `autocertify doctor`, a PDF safety check, spreadsheet-formula protection, and packaging for
  `pip install`.
- **Not built yet (on the public roadmap):** different templates by role, Google Drive upload,
  saved chat history.

## Numbers to quote
- Tests: 228 automated tests (unit, contract and edge cases) plus real-conversion tests in CI.
- Template types: 3 (.docx, .pptx, picture). Output types: 3 (PDF, PNG, JPG).
- Engines: 2 (Python, UiPath), checked by the same contract tests.

## Suggested slides (10)
1. **Title:** AutoCertify, name and team.
2. **Problem:** certificates by hand are slow and error-prone (data mistakes, wrong files).
3. **Idea:** chat plus RPA; who uses it.
4. **Architecture:** the diagram from the README (job folder as the contract).
5. **Live demo** (see `docs/DEMO_SCRIPT.md`).
6. **Validation and safety:** what is checked before and after, never trusting the robot.
7. **The UiPath robot:** what it does, how Python starts and checks it, the fallback.
8. **Results:** tests, template and output types, timings from your own run.
9. **Challenges and what I learned:** Word splits text into pieces; COM and threads; designing a
   contract between two programs; testing with fakes; spreadsheet formula injection.
10. **Open source and next steps:** MIT licence, `pip install autocertify`, the roadmap, the
    contribution guide.

## Methodology slide, updated
1. Requirements and design: the job-folder contract.
2. Data layer: loading, validation, file names, template placeholders.
3. Python engine and converters (Word, PowerPoint, LibreOffice), outputs, ZIP.
4. UiPath robot, started from Python, with checked results.
5. Web app, picture templates, chat commands, optional language model.
6. Email with safeguards; hardening and testing; packaging and documentation.
