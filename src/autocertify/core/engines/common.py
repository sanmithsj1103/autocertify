"""Pieces shared by more than one engine."""

import logging

logger = logging.getLogger(__name__)


def fill_templates(job, rows, template):
    """Make one filled-in copy of the template per person, in the job's work/ folder.

    Returns (pairs, errors): pairs is a list of (filled file, pdf to create);
    errors maps file_base -> a message for the people whose copy could not be made.
    """
    suffix = job.template_path.suffix.lower()
    pairs, errors = [], {}
    for row in rows:
        base = row["file_base"]
        filled = job.work_dir / f"{base}{suffix}"
        try:
            template.fill(row, filled)
            pairs.append((filled, job.pdf_dir / f"{base}.pdf"))
        except Exception as error:
            logger.exception("Could not fill the template for %s", base)
            errors[base] = f"Could not fill the template: {error}"
    return pairs, errors
