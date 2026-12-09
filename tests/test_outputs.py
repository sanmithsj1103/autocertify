import zipfile

from PIL import Image

from autocertify.core.jobs import create_job
from autocertify.core.outputs import finalize, make_zip, pdf_placeholders, pdf_to_png


def blank_pdf(path, size=(400, 300)):
    Image.new("RGB", size, "white").save(path, "PDF")


def test_pdf_to_png_makes_an_image(tmp_path):
    pdf, png = tmp_path / "a.pdf", tmp_path / "a.png"
    blank_pdf(pdf)
    pdf_to_png(pdf, png, dpi=72)
    assert Image.open(png).size[0] > 100


def test_higher_dpi_makes_a_bigger_image(tmp_path):
    pdf = tmp_path / "a.pdf"
    blank_pdf(pdf)
    pdf_to_png(pdf, tmp_path / "low.png", dpi=72)
    pdf_to_png(pdf, tmp_path / "high.png", dpi=144)
    assert Image.open(tmp_path / "high.png").size[0] == 2 * Image.open(tmp_path / "low.png").size[0]


def make_job(tmp_path, samples):
    rows = [{"file_base": b, "name": b, "email": f"{b}@x.com"} for b in ("Asha", "Ravi", "Mia")]
    job = create_job(tmp_path, samples / "template_basic.docx", rows)
    blank_pdf(job.pdf_dir / "Asha.pdf")
    blank_pdf(job.pdf_dir / "Mia.pdf")  # Ravi: engine says ok, but no PDF exists
    return job, rows


def test_finalize_covers_ok_failed_missing_and_silent(tmp_path, samples):
    job, rows = make_job(tmp_path, samples)
    status = {"Asha": ("ok", ""), "Ravi": ("ok", ""), "Mia": ("failed", "boom")}
    results = {r["file_base"]: r for r in finalize(job, rows, status, "pdf")}
    assert results["Asha"]["status"] == "generated"
    assert "no PDF" in results["Ravi"]["error"]
    assert results["Mia"]["error"] == "boom"
    silent = finalize(job, rows, {}, "pdf")  # the engine reported nothing at all
    assert all(r["status"] == "failed" for r in silent)


def test_finalize_png_and_zip(tmp_path, samples):
    job, rows = make_job(tmp_path, samples)
    status = {"Asha": ("ok", ""), "Ravi": ("failed", "x"), "Mia": ("ok", "")}
    results = finalize(job, rows, status, "png")
    assert (job.final_dir / "Asha.png").exists()
    with zipfile.ZipFile(make_zip(job, results)) as archive:
        assert sorted(archive.namelist()) == ["Asha.png", "Mia.png", "status.csv"]


def test_pdf_placeholders_reads_the_text_of_a_pdf(tmp_path, text_pdf):
    pdf = tmp_path / "a.pdf"
    text_pdf(pdf, "Dear {{NAME}}, role {{ROLE}}")
    assert pdf_placeholders(pdf) == {"name", "role"}


def test_a_pdf_without_text_has_no_placeholders(tmp_path):
    pdf = tmp_path / "a.pdf"
    blank_pdf(pdf)
    assert pdf_placeholders(pdf) == set()


def test_finalize_refuses_a_pdf_that_still_shows_the_name_placeholder(tmp_path, samples, text_pdf):
    rows = [{"file_base": "Asha", "name": "Asha"}, {"file_base": "Ravi", "name": "Ravi"}]
    job = create_job(tmp_path, samples / "template_basic.docx", rows)
    text_pdf(job.pdf_dir / "Asha.pdf", "Dear {{NAME}}")  # the robot forgot to fill the name
    text_pdf(job.pdf_dir / "Ravi.pdf", "Dear Ravi, {{EVENT}}")  # a left-over EVENT is allowed
    status = {"Asha": ("ok", ""), "Ravi": ("ok", "")}
    results = {r["file_base"]: r for r in finalize(job, rows, status, "pdf")}
    assert results["Asha"]["status"] == "failed"
    assert "not filled in" in results["Asha"]["error"]
    assert results["Ravi"]["status"] == "generated"
