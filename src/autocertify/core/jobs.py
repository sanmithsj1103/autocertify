"""Job folders: the contract between Python and the engines.

jobs/20261205_101500/
    job.json                what this job is
    input/template.docx     a copy of the template (or .pptx)
    input/participants.csv  cleaned rows: file_base, name, email, role, ...
    work/                   filled-in copies of the template (one per person)
    output/pdf/             <file_base>.pdf   (written by the engine)
    output/engine_status.csv   file_base,status,error   (written by the engine)
    output/final/           the files the user receives (PDF or PNG)
    status.csv              the final report, written by AutoCertify
    log.txt                 what happened, step by step
"""

import csv
import json
import logging
import shutil
import time
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

CONTRACT_VERSION = 1
PARTICIPANT_FIELDS_FIRST = ["file_base", "name", "email", "role"]
ENGINE_STATUS_FIELDS = ["file_base", "status", "error"]
OK = "ok"
FAILED = "failed"


@dataclass(frozen=True)
class Job:
    root: Path

    @property
    def input_dir(self):
        return self.root / "input"

    @property
    def work_dir(self):
        return self.root / "work"

    @property
    def pdf_dir(self):
        return self.root / "output" / "pdf"

    @property
    def final_dir(self):
        return self.root / "output" / "final"

    @property
    def participants_path(self):
        return self.input_dir / "participants.csv"

    @property
    def engine_status_path(self):
        return self.root / "output" / "engine_status.csv"

    @property
    def status_path(self):
        return self.root / "status.csv"

    @property
    def log_path(self):
        return self.root / "log.txt"

    @property
    def meta_path(self):
        return self.root / "job.json"

    @property
    def template_path(self):
        return next(self.input_dir.glob("template.*"))

    def meta(self):
        return json.loads(self.meta_path.read_text(encoding="utf-8"))


def _new_job_dir(base_dir):
    base_dir = Path(base_dir).resolve()  # absolute paths everywhere, so the robot can find things
    stamp = time.strftime("%Y%m%d_%H%M%S")
    candidate, number = base_dir / stamp, 1
    while candidate.exists():  # two jobs in the same second
        number += 1
        candidate = base_dir / f"{stamp}_{number}"
    candidate.mkdir(parents=True)
    return candidate


def create_job(base_dir, template_path, rows, **settings):
    """Create a job folder holding a copy of the template and the participant rows."""
    template_path = Path(template_path)
    job = Job(_new_job_dir(base_dir))
    for folder in (job.input_dir, job.work_dir, job.pdf_dir, job.final_dir):
        folder.mkdir(parents=True, exist_ok=True)

    shutil.copyfile(template_path, job.input_dir / f"template{template_path.suffix.lower()}")
    write_participants(job.participants_path, rows)
    meta = {
        "contract_version": CONTRACT_VERSION,
        "created": time.strftime("%Y-%m-%d %H:%M:%S"),
        "template": template_path.name,
        "row_count": len(rows),
        **settings,
    }
    job.meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return job


def write_participants(path, rows):
    extra = sorted({key for row in rows for key in row} - set(PARTICIPANT_FIELDS_FIRST))
    fields = PARTICIPANT_FIELDS_FIRST + extra
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, restval="")
        writer.writeheader()
        writer.writerows(rows)


def read_participants(path):
    with open(path, newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def write_engine_status(job, results):
    """results: list of (file_base, status, error)."""
    job.engine_status_path.parent.mkdir(parents=True, exist_ok=True)
    with open(job.engine_status_path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(ENGINE_STATUS_FIELDS)
        writer.writerows(results)


def read_engine_status(job):
    """Return {file_base: (status, error)}. A missing file means the engine reported nothing."""
    if not job.engine_status_path.exists():
        return {}
    rows = read_participants(job.engine_status_path)
    return {row["file_base"]: (row["status"], row.get("error", "")) for row in rows}


@contextmanager
def job_logging(job):
    """While this block runs, everything logged by AutoCertify is also written to log.txt."""
    handler = logging.FileHandler(job.log_path, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s", "%H:%M:%S"))
    package_logger = logging.getLogger("autocertify")
    previous_level = package_logger.level
    package_logger.setLevel(logging.DEBUG)
    package_logger.addHandler(handler)
    try:
        yield
    finally:
        package_logger.removeHandler(handler)
        package_logger.setLevel(previous_level)
        handler.close()
