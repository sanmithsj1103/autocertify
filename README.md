# AutoCertify

[![CI](https://github.com/sanmithsj1103/autocertify/actions/workflows/ci.yml/badge.svg)](https://github.com/sanmithsj1103/autocertify/actions/workflows/ci.yml)
[![Licence: MIT](https://img.shields.io/badge/licence-MIT-green.svg)](LICENSE)

Make personalised certificates in bulk. Give AutoCertify a **Word, PowerPoint or picture
template** and a **participant list** (CSV or Excel). Chat with it (or press buttons) to check
the list, preview one certificate, make them all as **PDF or images**, download a **ZIP**, or
**email** each person their own certificate. An optional **UiPath robot** can do the work.

![AutoCertify demo](docs/images/demo.gif)

> **Status: alpha (v0.1).** It works and is tested, but expect rough edges. See
> [Limitations](#limitations).

## Features

- **Templates:** `.docx`, `.pptx`, or a PNG/JPG picture (you click where the name goes).
- **Participant lists:** `.csv` or `.xlsx`. Comma, semicolon and tab files all work.
- **Checks before anything is made:** blank or duplicate names, very long names, characters that
  cannot be in file names, bad or repeated emails, placeholders the list cannot fill.
- **Dry run:** one sample certificate, shown on screen, before you commit to the whole batch.
- **Output:** PDF, PNG or JPG, one file per person, named after them, plus a ZIP.
- **Chat commands:** `validate`, `dry run`, `generate as png`, `download zip`, `send email`,
  `show failed`, `regenerate for Priya`, `regenerate failed`, `resend failed`, `help`.
  An optional free Gemini key lets it understand free-form sentences too.
- **Email with safeguards:** test mode by default (2 certificates to yourself), a confirmation
  step before emailing everyone, a pause between messages, and a log of what happened.
- **Two engines:** a pure-Python engine, and a UiPath RPA robot (Windows). If the robot cannot
  run, the app can fall back to Python and tell you so.

## Install

```
pip install autocertify
```

To work on the code, see [CONTRIBUTING.md](CONTRIBUTING.md).

**You also need something that can turn Word/PowerPoint files into PDF:**

| You have | What happens |
|---|---|
| Microsoft Word and PowerPoint (Windows) | Used automatically (best fidelity) |
| [LibreOffice](https://www.libreoffice.org/download/) (Windows, macOS, Linux) | Used automatically as the fallback |
| Neither | Certificates cannot be made. `autocertify doctor` will say so |

Run `autocertify doctor` to see what your computer can do and what to install.

## Quick start

### 1. Prepare your files

- In your template, type `{{NAME}}` where each person's name goes. Other placeholders such as
  `{{ROLE}}` or `{{EVENT}}` are filled from columns with the same name in your list.
- Your list needs a **Name** column. An **Email** column is only needed for emailing.

```
Name,Email,Role
Asha Rao,asha@example.com,Participation
Ravi Kumar,ravi@example.com,Achievement
```

### 2. Use the web app

```
autocertify run
```

Upload your files, then press **Validate**, **Dry run** and **Generate all**, or type the same
commands in the chat box. `help` lists everything.

### 3. Or use the command line

```
autocertify generate --template my_template.pptx --participants people.csv --format png
autocertify generate --template my_template.docx --participants people.csv --dry-run
```

Picture templates need to know where the name goes:

```
autocertify generate --template background.png --participants people.csv ^
    --image-settings settings.json
```
(see `samples/image_settings.json`).

Every run makes a **job folder** under `jobs/` with the certificates, a `status.csv` saying what
happened to each person, and a `log.txt`.

## Email (optional)

Put these in a file called `.env` next to where you run the app (see `.env.example`):

```
SMTP_USER=yourclub@gmail.com
SMTP_PASS=your-16-letter-app-password
SENDER_NAME=Organising Team
```

For Gmail you need an **App Password** (Google Account, Security, 2-Step Verification, App
passwords), not your normal password. Use a club or test account rather than a personal one, and
try test mode first.

## Free-text commands (optional)

Add `GEMINI_API_KEY=...` to `.env` (a free key from Google AI Studio). When the usual commands do
not match, your sentence is sent to Gemini, which may only answer with one action from a fixed
list. **It never sees your participant list, names or emails**, only the sentence you typed.

## The UiPath robot (optional, Windows)

The `uipath/` folder holds the UiPath Studio project that does the same job as the Python
engine. Install UiPath Studio (the Community edition is free), publish the project into
`uipath/packages/`, and choose **UiPath** as the engine. See [uipath/README.md](uipath/README.md).
This project is not affiliated with UiPath.

## How it works

```
web app / chat / command line
        |
   run_job()  ->  validate -> create a job folder -> engine -> check the files -> ZIP
                                                |
                            Python engine  or  UiPath robot
                    (they talk only through files in the job folder)
```

Engines receive nothing but a job folder, and their answers are checked, not trusted. A map of
the code is in [docs/MAP.md](docs/MAP.md).

## Privacy

Everything runs on your computer. Participant data is only sent anywhere when **you** email
certificates. See the Gemini note above.

## Limitations

- Very long names on picture templates may wrap onto two lines.
- Only the first page of a template is used for image output.
- The UiPath engine needs Windows, UiPath and Office.
- Template placeholders must look like `{{NAME}}`. Fancy fields (QR codes, signatures) are not
  supported yet.
- Not yet: different templates for different roles, Google Drive upload, saved chat history.
  These are on the [roadmap](docs/SEED_ISSUES.md).

## Contributing

Contributions are welcome. Start with [CONTRIBUTING.md](CONTRIBUTING.md) and look for issues
labelled `good first issue`.

## Licence

[MIT](LICENSE). AutoCertify is not affiliated with or endorsed by Microsoft, UiPath, Google or
The Document Foundation.
