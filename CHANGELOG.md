# Changelog

All notable changes are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] - YYYY-MM-DD

First public release.

### Added
- Templates: Word (`.docx`), PowerPoint (`.pptx`) and pictures (PNG/JPG, click to place the name).
- Participant lists from CSV (comma, semicolon, tab) and Excel, with automatic column-name
  recognition.
- Validation: blank and duplicate names, long names, unsafe file-name characters, digits in names,
  bad or repeated emails, template placeholders without a matching column, a 5000-row limit.
- Dry run with a preview, PDF / PNG / JPG output, ZIP download, per-person `status.csv`.
- Job folders as the contract between Python and the engines.
- Python engine (Word, PowerPoint or LibreOffice for PDF conversion) and a UiPath robot engine,
  with an automatic fallback from the robot to Python.
- Web app (`autocertify run`) and command line (`autocertify generate`).
- Chat commands with an optional Gemini fallback restricted to a fixed list of actions.
- Email with test mode, confirmation before real sending, pauses between messages, a log, and
  `resend failed`.
- `autocertify doctor` to check the computer.

### Security
- Spreadsheet formula injection is defused in `status.csv` and `email_log.csv`.
- File names cannot climb out of the output folder or start with formula characters.
