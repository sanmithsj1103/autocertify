# AutoCertifyEngine (the UiPath robot)

This folder holds the UiPath Studio project that makes certificates. AutoCertify (Python)
starts it with the UiPath Robot command line and talks to it only through files.

## The contract

**Arguments** (both In):

| Name | Type | Meaning |
|---|---|---|
| `in_JobFolder` | String | Path of the job folder, with forward slashes |
| `in_Prefilled` | Boolean | `True`: `work/` already holds a filled copy of the template for every person, so the robot only converts. `False`: the robot copies the template and fills it itself. |

**Reads** (inside the job folder):

- `input/template.docx` or `input/template.pptx`
- `input/participants.csv`: UTF-8, first row is the header. Always has `file_base` and `name`;
  may have `email`, `role` and any other columns. Every column can be used as a
  `{{COLUMN}}` placeholder in the template.

**Writes**:

- `work/<file_base>.<docx|pptx>`: the filled-in copy (when `in_Prefilled` is `False`)
- `output/pdf/<file_base>.pdf`: one PDF per person
- `output/engine_status.csv`: header `file_base,status,error`; one row per person;
  `status` is `ok` or `failed`; `error` says why

## Rules the robot must follow

1. One person failing must never stop the others (Try/Catch around each row).
2. **Always write `engine_status.csv`**, even when every row failed.
3. Say `ok` only when the PDF really exists.
4. No hard-coded paths: everything is built from `in_JobFolder`.

## Workflows

| File | Job |
|---|---|
| `Main.xaml` | Reads the CSV, loops over people, calls the right workflow, writes the status file |
| `ProcessWord.xaml` | One person, `.docx` template |
| `ProcessPowerPoint.xaml` | One person, `.pptx` template |

## Build and publish

Open the project in UiPath Studio, then Publish -> Custom -> `uipath/packages`.
The package must be named `AutoCertifyEngine`. Published `.nupkg` files are not committed to Git.