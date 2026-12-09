"""What every engine (Python, UiPath) must do."""

from abc import ABC, abstractmethod


class EngineError(Exception):
    """The engine could not run at all (as opposed to failing for one person)."""


class Engine(ABC):
    name = ""

    @abstractmethod
    def run(self, job):
        """Read the job folder and produce output/pdf/<file_base>.pdf for every row.

        Also write output/engine_status.csv (file_base,status,error) using
        jobs.write_engine_status. Return a short description of what was used.
        """
