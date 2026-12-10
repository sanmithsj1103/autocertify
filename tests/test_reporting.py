from autocertify.core.engines import PythonEngine
from autocertify.core.participants import Issue
from autocertify.core.pipeline import run_job
from autocertify.core.reporting import format_blocking, format_issues, format_result, result_rows


def test_no_issues_message():
    assert "Validation passed: 3 people" in format_issues([], 3)


def test_issues_are_listed_with_their_rows():
    issues = [Issue("warning", 4, "duplicate_name", "dup"),
              Issue("error", 7, "blank_name", "blank")]
    text = format_issues(issues, 5)
    assert "1 error(s) and 1 warning(s)" in text
    assert "(row 4)" in text and "(row 7)" in text


def test_blocking_message_lists_only_whole_file_errors():
    issues = [Issue("error", 0, "template_no_name", "no name tag"),
              Issue("error", 7, "blank_name", "x")]
    text = format_blocking(issues)
    assert "no name tag" in text and "blank" not in text


def test_result_text_and_rows(tmp_path, samples, make_converter):
    engine = PythonEngine(converter=make_converter(fail_for={"Priya_Nair"}))
    result = run_job(samples / "template_basic.docx", samples / "participants_clean.csv",
                     jobs_dir=tmp_path, engine=engine)
    text = format_result(result)
    assert "4 generated, 1 failed" in text and "Priya Nair" in text
    assert ["Priya Nair", "failed", "fake failure"] in result_rows(result)
