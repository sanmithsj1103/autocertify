import zipfile

import pytest

from autocertify.core.engines import Engine, PythonEngine
from autocertify.core.jobs import write_engine_status
from autocertify.core.pipeline import ValidationFailed, run_job


def run(tmp_path, samples, template="template_basic.docx", people="participants_clean.csv",
        converter=None, **options):
    engine = PythonEngine(converter=converter)
    return run_job(
        samples / template, samples / people, jobs_dir=tmp_path, engine=engine, **options
    )


def test_full_run_makes_pdfs_status_and_zip(tmp_path, samples, make_converter):
    result = run(tmp_path, samples, converter=make_converter())
    assert len(result.generated) == 5 and not result.failed
    assert (result.job.final_dir / "Priya_Nair.pdf").exists()
    assert result.job.status_path.exists()
    with zipfile.ZipFile(result.zip_path) as archive:
        assert "Priya_Nair.pdf" in archive.namelist()
        assert "status.csv" in archive.namelist()


def test_png_format(tmp_path, samples, make_converter):
    result = run(tmp_path, samples, converter=make_converter(), fmt="png")
    assert (result.job.final_dir / "Priya_Nair.png").exists()
    assert not (result.job.final_dir / "Priya_Nair.pdf").exists()


def test_pptx_template_works_too(tmp_path, samples, make_converter):
    result = run(tmp_path, samples, template="template_basic.pptx", converter=make_converter())
    assert len(result.generated) == 5
    assert (result.job.work_dir / "Priya_Nair.pptx").exists()


def test_one_failure_does_not_stop_the_others(tmp_path, samples, make_converter):
    result = run(tmp_path, samples, converter=make_converter(fail_for={"Priya_Nair"}))
    assert len(result.generated) == 4
    assert [r["name"] for r in result.failed] == ["Priya Nair"]
    assert result.failed[0]["error"] == "fake failure"
    with zipfile.ZipFile(result.zip_path) as archive:
        assert "Priya_Nair.pdf" not in archive.namelist()


def test_dry_run_makes_one_certificate_and_a_preview(tmp_path, samples, make_converter):
    result = run(tmp_path, samples, converter=make_converter(), dry_run=True)
    assert len(result.results) == 1
    assert result.preview.exists()
    assert result.zip_path is None


def test_messy_file_skips_blank_rows_and_numbers_duplicates(tmp_path, samples, make_converter):
    result = run(tmp_path, samples, people="participants_with_issues.csv",
                 converter=make_converter())
    names = sorted(r["file_base"] for r in result.results)
    assert len(names) == 7
    assert "priya_nair_2" in names
    assert any(i.code == "blank_name" for i in result.issues)


def test_template_without_name_placeholder_is_refused(tmp_path, samples, make_converter):
    from docx import Document

    template = tmp_path / "no_name.docx"
    Document().save(template)
    with pytest.raises(ValidationFailed) as error:
        run_job(template, samples / "participants_clean.csv", jobs_dir=tmp_path / "jobs",
                engine=PythonEngine(converter=make_converter()))
    assert error.value.issues[0].code == "template_no_name"


def test_unknown_format_is_refused(tmp_path, samples):
    with pytest.raises(ValueError, match="Unknown format"):
        run(tmp_path, samples, fmt="gif")


class ForgetfulEngine(Engine):
    """An engine that forgets to report on one person (a misbehaving robot, for example)."""

    name = "forgetful"

    def run(self, job):
        write_engine_status(job, [("Aarav_Sharma", "ok", "")])
        return "forgetful engine"


def test_missing_engine_report_is_treated_as_failure(tmp_path, samples):
    result = run_job(samples / "template_basic.docx", samples / "participants_clean.csv",
                     jobs_dir=tmp_path, engine=ForgetfulEngine())
    assert len(result.generated) == 0  # Aarav said ok, but there is no PDF file either
    assert len(result.failed) == 5


def test_jpg_format(tmp_path, samples, make_converter):
    result = run(tmp_path, samples, converter=make_converter(), fmt="jpg")
    assert (result.job.final_dir / "Priya_Nair.jpg").exists()


def test_a_picture_template_works_and_keeps_its_original(tmp_path, samples, make_converter):
    result = run(tmp_path, samples, template="template_image.png", converter=make_converter(),
                 image_settings=samples / "image_settings.json")
    assert len(result.generated) == 5
    assert (result.job.input_dir / "template.pptx").exists()
    assert (result.job.input_dir / "template_original.png").exists()
    assert (result.job.input_dir / "template_settings.json").exists()
    assert result.job.meta()["template_kind"] == "image"


def test_every_run_gets_a_preview_of_the_first_certificate(tmp_path, samples, make_converter):
    result = run(tmp_path, samples, converter=make_converter())
    assert result.preview == result.job.root / "preview.png"
    assert result.preview.exists()
