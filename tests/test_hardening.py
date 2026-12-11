"""Awkward input: the things real users and real spreadsheets do."""

import csv
import time
import unicodedata
import zipfile

import pytest
from docx import Document
from openpyxl import Workbook

from autocertify.core.engines import PythonEngine
from autocertify.core.participants import (
    MAX_PARTICIPANTS,
    load_participants,
    prepare_rows,
    safe_filename,
    validate_participants,
)
from autocertify.core.pipeline import ValidationFailed, run_job


def make_csv(path, text, encoding="utf-8"):
    path.write_bytes(text.encode(encoding))
    return path


def go(tmp_path, samples, people, converter, template="template_basic.docx", **options):
    return run_job(samples / template, people, jobs_dir=tmp_path / "jobs",
                   engine=PythonEngine(converter=converter), **options)


# ---- reading files ----------------------------------------------------------------------------
def test_semicolon_separated_files_from_european_excel(tmp_path):
    df = load_participants(make_csv(tmp_path / "p.csv", "Name;Email\nAsha;a@x.com\n"))
    assert list(df.columns) == ["name", "email"] and df.loc[0, "email"] == "a@x.com"


def test_tab_separated_files(tmp_path):
    df = load_participants(make_csv(tmp_path / "p.csv", "Name\tEmail\nAsha\ta@x.com\n"))
    assert df.loc[0, "name"] == "Asha"


def test_a_single_column_file_with_spaces_in_names(tmp_path):
    df = load_participants(make_csv(tmp_path / "p.csv", "Name\nAsha Rao\nRavi Kumar\n"))
    assert list(df["name"]) == ["Asha Rao", "Ravi Kumar"]


def test_old_windows_excel_encoding(tmp_path):
    df = load_participants(make_csv(tmp_path / "p.csv", "Name\nJosé Álvarez\n", "cp1252"))
    assert df.loc[0, "name"] == "José Álvarez"


def test_a_byte_order_mark_does_not_hide_the_name_column(tmp_path):
    df = load_participants(make_csv(tmp_path / "p.csv", "\ufeffName,Email\nAsha,a@x.com\n"))
    assert "name" in df.columns


def test_the_same_accent_typed_two_ways_is_one_name(tmp_path):
    composed = unicodedata.normalize("NFC", "Zoë")
    decomposed = unicodedata.normalize("NFD", "Zoë")
    df = load_participants(make_csv(tmp_path / "p.csv", f"Name\n{composed}\n{decomposed}\n"))
    assert df.loc[0, "name"] == df.loc[1, "name"]
    assert "duplicate_name" in [i.code for i in validate_participants(df)]


def test_only_the_first_excel_sheet_is_used(tmp_path):
    book = Workbook()
    book.active.append(["Name"])
    book.active.append(["Asha"])
    book.create_sheet("Other").append(["Name", "Ravi"])
    book.save(tmp_path / "p.xlsx")
    assert list(load_participants(tmp_path / "p.xlsx")["name"]) == ["Asha"]


def test_a_damaged_excel_file_is_a_friendly_error(tmp_path):
    broken = tmp_path / "p.xlsx"
    broken.write_bytes(b"this is not an excel file")
    with pytest.raises(ValueError, match="Could not read the participant file"):
        load_participants(broken)


def test_a_file_with_only_a_header(tmp_path, samples, make_converter):
    people = make_csv(tmp_path / "p.csv", "Name,Email\n")
    with pytest.raises(ValueError, match="no participants"):
        go(tmp_path, samples, people, make_converter())


def test_a_file_where_every_name_is_blank(tmp_path, samples, make_converter):
    people = make_csv(tmp_path / "p.csv", "Name,Email\n,a@x.com\n ,b@x.com\n")
    with pytest.raises(ValueError, match="no participants"):
        go(tmp_path, samples, people, make_converter())


def test_wrong_column_names_are_explained(tmp_path, samples, make_converter):
    people = make_csv(tmp_path / "p.csv", "Student,Mail\nAsha,a@x.com\n")  # these ARE aliases
    assert len(go(tmp_path, samples, people, make_converter()).generated) == 1
    people = make_csv(tmp_path / "q.csv", "Who,Where\nAsha,x\n")
    with pytest.raises(ValidationFailed) as error:
        go(tmp_path, samples, people, make_converter())
    assert "No Name column" in str(error.value)


# ---- templates --------------------------------------------------------------------------------
def test_a_damaged_template_is_a_friendly_error(tmp_path, samples, make_converter):
    broken = tmp_path / "t.docx"
    broken.write_bytes(b"not a real word file")
    with pytest.raises(ValueError, match="could not be read"):
        run_job(broken, samples / "participants_clean.csv", jobs_dir=tmp_path / "jobs",
                engine=PythonEngine(converter=make_converter()))


def test_a_damaged_picture_is_a_friendly_error(tmp_path, samples, make_converter):
    broken = tmp_path / "t.png"
    broken.write_bytes(b"not a picture")
    with pytest.raises(ValueError, match="picture could not be read"):
        run_job(broken, samples / "participants_clean.csv", jobs_dir=tmp_path / "jobs",
                engine=PythonEngine(converter=make_converter()))


def test_a_template_with_only_other_placeholders_is_refused(tmp_path, samples, make_converter):
    template = tmp_path / "t.docx"
    doc = Document()
    doc.add_paragraph("Certificate for {{ROLE}}")
    doc.save(template)
    with pytest.raises(ValidationFailed, match="NAME"):
        go(tmp_path, samples, samples / "participants_clean.csv", make_converter(),
           template=str(template))


def test_a_font_that_is_not_installed_does_not_stop_a_picture_template(tmp_path, samples,
                                                                       make_converter):
    settings = {"fields": [{"text": "{{NAME}}", "font": "NoSuchFontAnywhere", "size": 40}]}
    result = go(tmp_path, samples, samples / "participants_clean.csv", make_converter(),
                template="template_image.png", image_settings=settings)
    assert len(result.generated) == 5


# ---- size and safety --------------------------------------------------------------------------
def test_two_hundred_and_fifty_people(tmp_path, samples, make_converter):
    people = tmp_path / "big.csv"
    with people.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["Name", "Email"])
        for number in range(250):
            writer.writerow([f"Person Number{number}", f"p{number}@example.com"])
    started = time.time()
    result = go(tmp_path, samples, people, make_converter(), make_archive=True)
    assert len(result.generated) == 250 and time.time() - started < 60
    with zipfile.ZipFile(result.zip_path) as archive:
        assert len(archive.namelist()) == 251


def test_too_many_rows_are_refused_up_front(tmp_path, samples, make_converter):
    people = tmp_path / "huge.csv"
    people.write_text("Name\n" + "A\n" * (MAX_PARTICIPANTS + 1), encoding="utf-8")
    with pytest.raises(ValidationFailed, match="limit"):
        go(tmp_path, samples, people, make_converter())


@pytest.mark.parametrize("name", ["../../evil", "..\\..\\evil", "C:\\Windows\\win", "a/b/c"])
def test_names_cannot_climb_out_of_the_output_folder(name):
    cleaned = safe_filename(name)
    assert "/" not in cleaned and "\\" not in cleaned and ":" not in cleaned
    assert not cleaned.startswith(".")


def test_a_name_that_looks_like_a_spreadsheet_formula_is_defused(tmp_path, samples,
                                                                  make_converter):
    people = make_csv(tmp_path / "p.csv", 'Name,Email\n"=HYPERLINK(""http://evil"")",a@x.com\n')
    result = go(tmp_path, samples, people, make_converter())

    def first_cells(text):
        row = next(csv.DictReader(text.splitlines()))
        return row["file_base"], row["name"]

    for status in (result.job.status_path.read_text(encoding="utf-8"),
                   zipfile.ZipFile(result.zip_path).read("status.csv").decode("utf-8")):
        file_base, name = first_cells(status)
        assert not file_base.startswith(("=", "+", "-", "@"))
        assert name.startswith("'=")  # the apostrophe stops Excel from running it


def test_duplicate_names_never_overwrite_each_other():
    import pandas as pd

    df = pd.DataFrame({"name": ["Asha"] * 30})
    bases = [r["file_base"] for r in prepare_rows(df)]
    assert len(set(b.casefold() for b in bases)) == 30


def test_digits_in_a_name_are_flagged(tmp_path):
    df = load_participants(make_csv(tmp_path / "p.csv", "Name,Email\nAsha 2,a@x.com\n"))
    assert [i.code for i in validate_participants(df)] == ["digits_in_name"]
