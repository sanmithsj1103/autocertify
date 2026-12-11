"""The whole job from start to finish: validate, create the job folder, run the engine,
make the final files. The command line and (later) the web UI both call run_job()."""

import logging
import shutil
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
from .templates.image_template import coerce_settings, is_image, prepared_template, save_settings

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


def make_preview(job, results):
    """A picture of the first certificate that worked (for the screen). Never stops a job."""
    first = next((r for r in results if r["status"] == outputs.GENERATED), None)
    if first is None:
        return None
    preview = job.root / "preview.png"
    try:
        outputs.pdf_to_png(job.pdf_dir / f"{first['file_base']}.pdf", preview)
    except Exception:
        logger.warning("Could not make the preview image", exc_info=True)
        return None
    return preview


def check_inputs(template_path, participants_path, image_settings=None):
    """Load and validate. Returns (rows, issues); raises ValidationFailed on blocking problems."""
    with prepared_template(template_path, image_settings) as template:
        return _check(template, participants_path)


def _read_placeholders(template):
    try:
        return template.placeholders()
    except Exception as error:  # a damaged file, or one that is not really a Word/PowerPoint file
        raise ValueError(
            f"The template could not be read ({type(error).__name__}). "
            "Is it a valid .docx or .pptx file?"
        ) from None


def filter_rows(rows, wanted):
    """Keep the people whose name contains one of the given texts (or whose file name is exact)."""
    queries = [w.strip().casefold() for w in wanted if w.strip()]
    kept = [
        row for row in rows
        if any(q in row["name"].casefold() or q == row["file_base"].casefold() for q in queries)
    ]
    if not kept:
        raise ValueError(f"No participant matches: {', '.join(wanted)}")
    return kept


def _check(template_path, participants_path):
    df = load_participants(participants_path)
    template = load_template(template_path)
    issues = validate_participants(df)
    if "name" in df.columns:
        issues += check_placeholders(_read_placeholders(template), df.columns)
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
    image_settings=None,
    only=None,
):
    """Create certificates. With dry_run=True only the first person is processed
    and a preview image is made."""
    if fmt not in FORMATS:
        raise ValueError(f"Unknown format '{fmt}'. Choose from: {', '.join(FORMATS)}")
    engine = engine if isinstance(engine, Engine) else get_engine(engine)
    original = Path(template_path)

    with prepared_template(original, image_settings) as template:
        rows, issues = _check(template, participants_path)
        if only:
            rows = filter_rows(rows, only)
        if dry_run:
            rows = rows[:1]
        job = create_job(
            jobs_dir, template, rows,
            mode="dry_run" if dry_run else "full", output_format=fmt, engine=engine.name,
            template_kind="image" if is_image(original) else original.suffix.lower().lstrip("."),
        )
        if is_image(original):  # keep the picture and settings so the job can be understood later
            shutil.copyfile(original, job.input_dir / f"template_original{original.suffix.lower()}")
            save_settings(coerce_settings(image_settings), job.input_dir / "template_settings.json")
    with job_logging(job):
        logger.info("Job %s: %d certificates, format=%s, dry_run=%s",
                    job.root.name, len(rows), fmt, dry_run)
        engine_used = engine.run(job)
        participants = read_participants(job.participants_path)
        results = outputs.finalize(job, participants, read_engine_status(job), fmt)

        preview = make_preview(job, results)

        zip_path = None
        if make_archive and not dry_run and any(r["status"] == outputs.GENERATED for r in results):
            zip_path = outputs.make_zip(job, results)
        made = sum(r["status"] == outputs.GENERATED for r in results)
        logger.info("Finished: %d generated, %d failed", made, len(results) - made)
    return JobResult(job, engine_used, results, issues, preview, zip_path)
