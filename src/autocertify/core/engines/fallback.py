"""Try one engine; if it cannot run at all, use another and say so."""

import logging

from .base import Engine, EngineError

logger = logging.getLogger(__name__)


class FallbackEngine(Engine):
    def __init__(self, primary, backup):
        self.primary = primary
        self.backup = backup
        self.name = primary.name  # this is what job.json records

    def run(self, job):
        try:
            return self.primary.run(job)
        except EngineError as error:
            logger.warning("%s engine could not run (%s); using %s instead",
                           self.primary.name, error, self.backup.name)
            job.engine_status_path.unlink(missing_ok=True)  # forget what the primary left behind
            used = self.backup.run(job)
            return f"{used} [fallback: {self.primary.name} failed: {error}]"
