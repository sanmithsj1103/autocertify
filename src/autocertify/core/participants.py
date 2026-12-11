"""Loading, checking and preparing the participant list."""

import re
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

MAX_NAME_LENGTH = 40
MAX_PARTICIPANTS = 5000  # a safety limit for one job
FILENAME_BAD_CHARS = '\\/:*?"<>|'
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
WINDOWS_RESERVED = {"con", "prn", "aux", "nul"}
WINDOWS_RESERVED |= {f"com{i}" for i in range(1, 10)}
WINDOWS_RESERVED |= {f"lpt{i}" for i in range(1, 10)}

# Different people name their columns differently. Map the common spellings
# to the three names the rest of the program uses.
COLUMN_ALIASES = {
    "name": {
        "name", "full name", "fullname", "participant", "participant name", "student",
        "student name", "attendee", "attendee name", "member", "candidate",
    },
    "email": {"email", "e-mail", "email address", "email id", "mail"},
    "role": {"role", "type", "category", "certificate type"},
}

ERROR = "error"
WARNING = "warning"


class ParticipantFileError(ValueError):
    """The participant file cannot be used; the message is written for the user."""


# --------------------------------------------------------------------------- loading
def _standard_column(raw):
    key = str(raw).strip().lower()
    for standard, aliases in COLUMN_ALIASES.items():
        if key in aliases:
            return standard
    return re.sub(r"\s+", "_", key)  # "Event Name" -> "event_name"


def _detect_delimiter(path, encoding):
    """Excel in some countries saves CSV with ';' (or tabs). Look at the header line to decide."""
    with open(path, encoding=encoding, newline="") as handle:
        header = handle.readline()
    counts = {delimiter: header.count(delimiter) for delimiter in (",", ";", "\t", "|")}
    best = max(counts, key=counts.get)
    return best if counts[best] > 0 else ","


def _read_csv(path):
    # Excel on Windows often saves CSV as cp1252, so try UTF-8 first, then cp1252.
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            delimiter = _detect_delimiter(path, encoding)
            return pd.read_csv(
                path, dtype=str, keep_default_na=False, encoding=encoding, sep=delimiter
            )
        except UnicodeDecodeError:
            continue
    raise ParticipantFileError("Could not read the CSV file: unknown text encoding.")


def load_participants(path):
    """Read a CSV or Excel file into a DataFrame of clean text columns."""
    path = Path(path)
    suffix = path.suffix.lower()
    try:
        if suffix in (".xlsx", ".xlsm"):
            df = pd.read_excel(path, dtype=str, keep_default_na=False)
        elif suffix in (".csv", ".txt"):
            df = _read_csv(path)
        else:
            raise ParticipantFileError(
                f"Unsupported participant file type '{suffix}'. Use .csv or .xlsx.")
    except pd.errors.EmptyDataError:
        raise ParticipantFileError("The participant file is empty.") from None
    except ParticipantFileError:
        raise  # our own clear messages
    except Exception as error:  # a damaged or password-protected file, for example
        raise ParticipantFileError(
            f"Could not read the participant file ({type(error).__name__}). "
            "Is it a valid .csv or .xlsx file?"
        ) from None
    df.columns = [_standard_column(c) for c in df.columns]
    df = df.loc[:, ~df.columns.duplicated()]  # if two columns map to one name, keep the first
    # Strip spaces, and store accents in one standard way so "Zoë" typed two ways is one name.
    return df.apply(lambda column: column.str.strip().str.normalize("NFC"))


# ------------------------------------------------------------------------ file names
def safe_filename(name):
    """Turn a person's name into something safe to use as a file name."""
    cleaned = "".join(ch for ch in name if ch not in FILENAME_BAD_CHARS and ch.isprintable())
    cleaned = re.sub(r"\s+", "_", cleaned.strip())
    cleaned = cleaned.lstrip("=+-@")  # no file names that spreadsheets would treat as formulas
    cleaned = cleaned.strip("._")[:80].rstrip("._")
    if not cleaned:
        return "certificate"
    if cleaned.split(".")[0].casefold() in WINDOWS_RESERVED:
        cleaned = "_" + cleaned  # Windows will not allow a file called CON or NUL
    return cleaned


# ---------------------------------------------------------------------------- issues
@dataclass(frozen=True)
class Issue:
    level: str  # "error" or "warning"
    row: int  # spreadsheet row number; 0 means "the whole file"
    code: str  # short machine-readable label, used by tests
    message: str  # sentence for humans


def _sheet_row(index):
    return index + 2  # row 1 of the sheet is the header, and pandas starts counting at 0


def check_blank_names(df):
    return [
        Issue(ERROR, _sheet_row(i), "blank_name", "Name is blank; this row will be skipped.")
        for i, name in df["name"].items()
        if not name
    ]


def check_duplicate_names(df):
    issues, first_seen = [], {}
    for i, name in df["name"].items():
        if not name:
            continue
        key = name.casefold()
        if key in first_seen:
            msg = f"'{name}' also appears in row {first_seen[key]}; its file name gets a number."
            issues.append(Issue(WARNING, _sheet_row(i), "duplicate_name", msg))
        else:
            first_seen[key] = _sheet_row(i)
    return issues


def check_long_names(df):
    return [
        Issue(
            WARNING,
            _sheet_row(i),
            "long_name",
            f"Name is {len(name)} characters long and may not fit on the certificate.",
        )
        for i, name in df["name"].items()
        if len(name) > MAX_NAME_LENGTH
    ]


def check_filename_characters(df):
    return [
        Issue(
            WARNING,
            _sheet_row(i),
            "bad_characters",
            f"'{name}' has characters not allowed in file names; they are removed from it.",
        )
        for i, name in df["name"].items()
        if any(ch in FILENAME_BAD_CHARS for ch in name)
    ]


def check_digits_in_names(df):
    return [
        Issue(WARNING, _sheet_row(i), "digits_in_name", f"'{name}' contains digits; is it a typo?")
        for i, name in df["name"].items()
        if any(ch.isdigit() for ch in name)
    ]


def check_emails(df):
    if "email" not in df.columns:
        return []
    issues, first_seen = [], {}
    for i, (name, email) in enumerate(zip(df["name"], df["email"], strict=True)):
        if not name:
            continue  # this row is skipped anyway
        if not email:
            msg = f"No email for '{name}'."
            issues.append(Issue(WARNING, _sheet_row(i), "missing_email", msg))
        elif not EMAIL_RE.match(email):
            msg = f"'{email}' is not a valid email."
            issues.append(Issue(WARNING, _sheet_row(i), "invalid_email", msg))
        elif email.casefold() in first_seen:
            msg = f"'{email}' also appears in row {first_seen[email.casefold()]}."
            issues.append(Issue(WARNING, _sheet_row(i), "duplicate_email", msg))
        else:
            first_seen[email.casefold()] = _sheet_row(i)
    return issues


# To add a validation rule: write a function like the ones above and add it here.
RULES = [
    check_blank_names,
    check_duplicate_names,
    check_long_names,
    check_filename_characters,
    check_digits_in_names,
    check_emails,
]


def validate_participants(df):
    """Run every rule and return the list of issues, ordered by row."""
    if "name" not in df.columns:
        msg = f"No Name column found. Columns present: {list(df.columns)}"
        return [Issue(ERROR, 0, "missing_column", msg)]
    issues = []
    if len(df) > MAX_PARTICIPANTS:
        msg = f"The file has {len(df)} rows; the limit for one job is {MAX_PARTICIPANTS}."
        return [Issue(ERROR, 0, "too_many_rows", msg)]
    if "email" not in df.columns:
        msg = "No Email column: certificates cannot be emailed."
        issues.append(Issue(WARNING, 0, "missing_column", msg))
    for rule in RULES:
        issues.extend(rule(df))
    return sorted(issues, key=lambda issue: issue.row)


def check_placeholders(placeholders, columns):
    """Compare the template's {{PLACEHOLDERS}} with the participant file's columns."""
    issues = []
    if "name" not in placeholders:
        msg = "The template has no {{NAME}} placeholder."
        issues.append(Issue(ERROR, 0, "template_no_name", msg))
    for ph in sorted(placeholders - set(columns) - {"name"}):
        tag = "{{" + ph.upper() + "}}"
        msg = f"The template uses {tag} but the file has no '{ph}' column; it stays unchanged."
        issues.append(Issue(WARNING, 0, "template_unmatched", msg))
    return issues


# --------------------------------------------------------------------------- preparing
def prepare_rows(df):
    """Make the list of certificates to create: skip blank names, give each a unique file name."""
    rows, used = [], set()
    for index, record in df.iterrows():
        name = record["name"]
        if not name:
            continue
        base = safe_filename(name)
        candidate, number = base, 1
        while candidate.casefold() in used:  # Windows file names ignore upper/lower case
            number += 1
            candidate = f"{base}_{number}"
        used.add(candidate.casefold())
        row = dict(record)
        row["file_base"] = candidate
        row["source_row"] = _sheet_row(index)
        rows.append(row)
    return rows
