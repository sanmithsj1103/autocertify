# AutoCertify

Generate personalised certificates in bulk from a Word or PowerPoint template and a
participant list (CSV or Excel). Output PDF or PNG, as a ZIP.

> Status: early development. Works from the command line; chatbot interface coming soon.

## Install (from source, for now)

```
git clone https://github.com/YOUR_USERNAME/autocertify.git
cd autocertify
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
```

## Quick start

1. Put `{{NAME}}` in your template where the name should go. Other placeholders
   such as `{{ROLE}}` or `{{EVENT}}` work if your list has a matching column.
2. Make a list with a `Name` column (and optionally `Email`, `Role`, ...).
3. Run:

```
autocertify generate --template my_template.pptx --participants people.csv --format png
```

Try `--dry-run` first: it makes one sample certificate and shows where it is.

## Requirements

- Python 3.11+
- To make PDFs: Microsoft Word / PowerPoint (Windows), or LibreOffice (any system).

## Licence

MIT. Not affiliated with Microsoft, LibreOffice or UiPath.
