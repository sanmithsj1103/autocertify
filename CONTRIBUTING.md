# Contributing to AutoCertify

Thank you for helping! This guide gets you from nothing to a pull request.

## Set up

```
git clone https://github.com/sanmithsj1103/autocertify.git
cd autocertify
python -m venv .venv
.venv\Scripts\activate          # Windows;  on macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
pre-commit install
```

Run the checks (they must pass before a pull request is merged):

```
pytest
ruff check .
```

Tests that need LibreOffice are marked `integration` and skip themselves when it is missing.
Tests never need Word, PowerPoint or UiPath: fakes stand in for them.

## Finding your way around

[docs/MAP.md](docs/MAP.md) says "to change X, edit Y". The short version: all the real work is in
`src/autocertify/core/`, the chat commands are in `chat/`, and `app.py` is only the web page.

## Common contributions

| You want to... | Do this |
|---|---|
| Add a validation rule | Write a `check_*` function in `core/participants.py`, add it to `RULES`, add a test |
| Support a new template type | New class in `core/templates/`, register it in `core/templates/__init__.py` |
| Add a PDF converter | New class in `core/converters/`, add it to `all_converters()` |
| Add an engine | New class in `core/engines/`, add it to `ENGINES`, and make it pass the contract tests |
| Add a chat command | Add the words to `chat/intents.py`, the action to `chat/actions.py`, a test |

## Pull requests

1. Open or comment on an issue first for anything bigger than a small fix.
2. Create a branch, make focused changes, and **add or update tests**.
3. Update the docs and `CHANGELOG.md` (under "Unreleased") if behaviour changes.
4. Make sure `pytest` and `ruff check .` pass. CI will run them on Windows and Linux.
5. Never include real participant data, certificates, passwords or API keys. Use the fake data
   in `samples/`.
6. Explain *why* in the pull request description.

Be patient: reviews are done by volunteers.

## Reporting problems

Use the issue templates. Run `autocertify doctor` and include its output. For security problems,
**do not open a public issue**; see [SECURITY.md](SECURITY.md).

## Conduct

Be kind and assume good intent. Everyone taking part is expected to follow the project's
[Code of Conduct](CODE_OF_CONDUCT.md).

## Licence

By contributing you agree that your work is released under the [MIT licence](LICENSE).
