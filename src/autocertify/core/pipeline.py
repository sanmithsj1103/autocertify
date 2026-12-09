"""The whole job from start to finish: validate, create the job folder, run the engine,
make the final files. The command line and (later) the web UI both call run_job()."""

import logging
from dataclasses import dataclass, field
from pathlib import Path

from . import outputs
from .engines import Engine, get_engine
from .jobs import Job, create_job, job_logging, read_engine_status, read_participants
from .participants import (
    ERROR,
    check_placeholders,
    load_participants,
    prepare_rows,
    validate_participants,
)
from .templates import load_template

logger = logging.getLogger(__name__)

FORMATS = ("pdf", "png", "jpg")


class ValidationFailed(Exception):
    """The input has problems that make it impossible to continue."""

    def __init__(self, issues):
        self.issues = issues
        super().__init__("; ".join(i.message for i in issues if i.level == ERROR))


@dataclass
class JobResult:
    job: Job
    engine_used: str
    results: list
    issues: list
    preview: Path | None = None
    zip_path: Path | None = None
    notes: list = field(default_factory=list)

    @property
    def generated(self):
        return [r for r in self.results if r["status"] == outputs.GENERATED]

    @property
    def failed(self):
        return [r for r in self.results if r["status"] != outputs.GENERATED]


def check_inputs(template_path, participants_path):
    """Load and validate. Returns (rows, issues); raises ValidationFailed on blocking problems."""
    df = load_participants(participants_path)
    template = load_template(template_path)
    issues = validate_participants(df)
    if "name" in df.columns:
        issues += check_placeholders(template.placeholders(), df.columns)
    if any(i.level == ERROR and i.row == 0 for i in issues):  # row 0 = problem with the whole file
        raise ValidationFailed(issues)
    rows = prepare_rows(df)
    if not rows:
        raise ValueError("There are no participants with a name, so nothing can be generated.")
    return rows, issues


def run_job(
    template_path,
    participants_path,
    jobs_dir="jobs",
    fmt="pdf",
    engine="python",
    dry_run=False,
    make_archive=True,
):
    """Create certificates. With dry_run=True only the first person is processed
    and a preview image is made."""
    if fmt not in FORMATS:
        raise ValueError(f"Unknown format '{fmt}'. Choose from: {', '.join(FORMATS)}")
    rows, issues = check_inputs(template_path, participants_path)
    if dry_run:
        rows = rows[:1]
    engine = engine if isinstance(engine, Engine) else get_engine(engine)

    job = create_job(
        jobs_dir, template_path, rows,
        mode="dry_run" if dry_run else "full", output_format=fmt, engine=engine.name,
    )
    with job_logging(job):
        logger.info("Job %s: %d certificates, format=%s, dry_run=%s",
                    job.root.name, len(rows), fmt, dry_run)
        engine_used = engine.run(job)
        participants = read_participants(job.participants_path)
        results = outputs.finalize(job, participants, read_engine_status(job), fmt)

        preview = None
        if dry_run and results and results[0]["status"] == outputs.GENERATED:
            preview = job.final_dir / "preview.png"
            outputs.pdf_to_png(job.pdf_dir / f"{results[0]['file_base']}.pdf", preview)

        zip_path = None
        if make_archive and not dry_run and any(r["status"] == outputs.GENERATED for r in results):
            zip_path = outputs.make_zip(job, results)
        made = sum(r["status"] == outputs.GENERATED for r in results)
        logger.info("Finished: %d generated, %d failed", made, len(results) - made)
    return JobResult(job, engine_used, results, issues, preview, zip_path)
