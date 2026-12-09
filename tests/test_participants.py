from pathlib import Path

import pytest

from autocertify.core.participants import (
    check_placeholders,
    load_participants,
    prepare_rows,
    safe_filename,
    validate_participants,
)

SAMPLES = Path(__file__).resolve().parent.parent / "samples"


# ---- safe_filename ---------------------------------------------------------
@pytest.mark.parametrize(
    "name, expected",
    [
        ("Rahul Verma", "Rahul_Verma"),
        ("  Priya   Nair ", "Priya_Nair"),
        ("Test: User <Draft>", "Test_User_Draft"),
        ("A/B\\C", "ABC"),
        ("", "certificate"),
        ("???", "certificate"),
        ("CON", "_CON"),
        ("name.", "name"),
        ("Rohan D'Souza", "Rohan_D'Souza"),
    ],
)
def test_safe_filename(name, expected):
    assert safe_filename(name) == expected


def test_safe_filename_is_not_too_long():
    assert len(safe_filename("x" * 500)) <= 80


# ---- loading ---------------------------------------------------------------
def test_columns_are_standardised(tmp_path):
    f = tmp_path / "p.csv"
    f.write_text("Full Name,E-mail,Category,Event Name\nAsha,a@x.com,Win,Hack\n", encoding="utf-8")
    df = load_participants(f)
    assert list(df.columns) == ["name", "email", "role", "event_name"]


def test_values_are_stripped(tmp_path):
    f = tmp_path / "p.csv"
    f.write_text("Name,Email\n  Asha  , a@x.com \n", encoding="utf-8")
    df = load_participants(f)
    assert df.loc[0, "name"] == "Asha"
    assert df.loc[0, "email"] == "a@x.com"


def test_name_NA_is_not_treated_as_missing(tmp_path):
    f = tmp_path / "p.csv"
    f.write_text("Name,Email\nNA,na@x.com\n", encoding="utf-8")
    assert load_participants(f).loc[0, "name"] == "NA"


def test_excel_file_loads(tmp_path):
    pd = pytest.importorskip("pandas")
    f = tmp_path / "p.xlsx"
    pd.DataFrame({"Name": ["Asha"], "Email": ["a@x.com"]}).to_excel(f, index=False)
    assert load_participants(f).loc[0, "name"] == "Asha"


def test_unsupported_type_is_rejected(tmp_path):
    f = tmp_path / "p.pdf"
    f.write_text("x")
    with pytest.raises(ValueError, match="Unsupported"):
        load_participants(f)


def test_empty_file_is_rejected(tmp_path):
    f = tmp_path / "p.csv"
    f.write_text("")
    with pytest.raises(ValueError, match="empty"):
        load_participants(f)


# ---- validation ------------------------------------------------------------
def codes(issues):
    return [(i.row, i.code) for i in issues]


def test_clean_sample_has_no_issues():
    df = load_participants(SAMPLES / "participants_clean.csv")
    assert validate_participants(df) == []


def test_messy_sample_reports_every_problem():
    df = load_participants(SAMPLES / "participants_with_issues.csv")
    found = codes(validate_participants(df))
    assert (4, "duplicate_name") in found  # 'priya nair' vs 'Priya Nair', ignoring case
    assert (5, "long_name") in found
    assert (6, "bad_characters") in found
    assert (6, "invalid_email") in found
    assert (7, "blank_name") in found
    assert (8, "duplicate_email") in found
    assert (9, "missing_email") in found


def test_missing_name_column_is_an_error(tmp_path):
    f = tmp_path / "p.csv"
    f.write_text("Email\na@x.com\n", encoding="utf-8")
    issues = validate_participants(load_participants(f))
    assert codes(issues) == [(0, "missing_column")]
    assert issues[0].level == "error"


def test_missing_email_column_is_only_a_warning(tmp_path):
    f = tmp_path / "p.csv"
    f.write_text("Name\nAsha\n", encoding="utf-8")
    issues = validate_participants(load_participants(f))
    assert [(i.level, i.code) for i in issues] == [("warning", "missing_column")]


def test_template_without_name_placeholder_is_an_error():
    issues = check_placeholders({"role"}, ["name", "email", "role"])
    assert [(i.level, i.code) for i in issues] == [("error", "template_no_name")]


def test_unmatched_placeholder_is_a_warning():
    issues = check_placeholders({"name", "event"}, ["name", "email"])
    assert [(i.level, i.code) for i in issues] == [("warning", "template_unmatched")]


# ---- preparing -------------------------------------------------------------
def test_prepare_rows_numbers_duplicates_and_skips_blanks():
    df = load_participants(SAMPLES / "participants_with_issues.csv")
    rows = prepare_rows(df)
    bases = [r["file_base"] for r in rows]
    assert len(rows) == 7  # 8 data rows minus the blank one
    assert bases[1] == "Priya_Nair"
    assert bases[2] == "priya_nair_2"  # same name apart from case -> numbered
    assert len(set(b.casefold() for b in bases)) == len(bases)


def test_numbering_does_not_collide_with_a_real_name(tmp_path):
    f = tmp_path / "p.csv"
    f.write_text("Name\nRahul\nRahul\nRahul 2\n", encoding="utf-8")
    bases = [r["file_base"] for r in prepare_rows(load_participants(f))]
    assert bases == ["Rahul", "Rahul_2", "Rahul_2_2"]

def test_digits_in_name_is_a_warning(tmp_path):
    f = tmp_path / "p.csv"
    f.write_text("Name,Email\nAsha 2,a@x.com\n", encoding="utf-8")
    assert (2, "digits_in_name") in codes(validate_participants(load_participants(f)))
