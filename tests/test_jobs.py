import logging

from autocertify.core.jobs import (
    create_job,
    job_logging,
    read_engine_status,
    read_participants,
    write_engine_status,
)

ROWS = [
    {"file_base": "Asha", "name": "Asha", "email": "a@x.com", "role": "Winner", "event": "Hack"},
    {"file_base": "Ravi", "name": "Ravi", "email": "", "role": "", "event": "Hack"},
]


def test_create_job_builds_the_folder_layout(tmp_path, samples):
    job = create_job(tmp_path, samples / "template_basic.docx", ROWS, output_format="pdf")
    assert job.template_path.name == "template.docx"
    assert job.pdf_dir.is_dir() and job.final_dir.is_dir() and job.work_dir.is_dir()
    meta = job.meta()
    assert meta["contract_version"] == 1
    assert meta["row_count"] == 2
    assert meta["output_format"] == "pdf"


def test_participants_csv_starts_with_the_agreed_columns(tmp_path, samples):
    job = create_job(tmp_path, samples / "template_basic.docx", ROWS)
    header = job.participants_path.read_text(encoding="utf-8").splitlines()[0]
    assert header.startswith("file_base,name,email,role")
    assert "event" in header
    assert read_participants(job.participants_path)[0]["name"] == "Asha"


def test_two_jobs_in_the_same_second_get_different_folders(tmp_path, samples):
    first = create_job(tmp_path, samples / "template_basic.docx", ROWS)
    second = create_job(tmp_path, samples / "template_basic.docx", ROWS)
    assert first.root != second.root


def test_engine_status_round_trip(tmp_path, samples):
    job = create_job(tmp_path, samples / "template_basic.docx", ROWS)
    assert read_engine_status(job) == {}  # nothing written yet
    write_engine_status(job, [("Asha", "ok", ""), ("Ravi", "failed", "boom")])
    assert read_engine_status(job) == {"Asha": ("ok", ""), "Ravi": ("failed", "boom")}


def test_job_logging_writes_to_log_txt(tmp_path, samples):
    job = create_job(tmp_path, samples / "template_basic.docx", ROWS)
    with job_logging(job):
        logging.getLogger("autocertify.test").debug("hello from the test")
    assert "hello from the test" in job.log_path.read_text(encoding="utf-8")
