"""The reference engine: fills the template and converts it to PDF, all from Python."""

import logging

from ..converters import pick_converter
from ..jobs import FAILED, OK, read_participants, write_engine_status
from ..templates import load_template
from .base import Engine

logger = logging.getLogger(__name__)


class PythonEngine(Engine):
    name = "python"

    def __init__(self, converter=None, prefer="auto"):
        self.converter = converter  # tests pass in a fake one
        self.prefer = prefer

    def run(self, job):
        rows = read_participants(job.participants_path)
        template_path = job.template_path
        template = load_template(template_path)
        converter = self.converter or pick_converter(template_path.suffix.lower(), self.prefer)
        logger.info("Python engine: %d rows, converting with %s", len(rows), converter.name)

        errors = {}  # file_base -> problem
        pairs = []  # (filled file, pdf to create)
        for row in rows:
            base = row["file_base"]
            filled = job.work_dir / f"{base}{template_path.suffix.lower()}"
            try:
                template.fill(row, filled)
                pairs.append((filled, job.pdf_dir / f"{base}.pdf"))
            except Exception as error:
                logger.exception("Could not fill the template for %s", base)
                errors[base] = f"Could not fill the template: {error}"

        failed_sources = converter.convert_many(pairs)
        for source, destination in pairs:
            base = destination.stem
            if source in failed_sources:
                errors[base] = failed_sources[source]
            elif not destination.exists():
                errors[base] = "The converter finished but no PDF appeared"

        write_engine_status(
            job,
            [(r["file_base"], FAILED if r["file_base"] in errors else OK,
              errors.get(r["file_base"], "")) for r in rows],
        )
        return f"Python engine ({converter.name})"
