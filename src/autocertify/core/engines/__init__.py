"""Engine registry."""

from .base import Engine, EngineError
from .python_engine import PythonEngine

ENGINES = {"python": PythonEngine}


def get_engine(name, **options):
    try:
        return ENGINES[name](**options)
    except KeyError:
        raise EngineError(f"Unknown engine '{name}'. Choose from: {', '.join(ENGINES)}") from None


__all__ = ["ENGINES", "Engine", "EngineError", "PythonEngine", "get_engine"]
