"""Engine registry."""

from .base import Engine, EngineError
from .fallback import FallbackEngine
from .python_engine import PythonEngine
from .uipath_engine import UiPathEngine

ENGINES = {"python": PythonEngine, "uipath": UiPathEngine}


def get_engine(name, **options):
    try:
        engine_class = ENGINES[name]
    except KeyError:
        raise EngineError(f"Unknown engine '{name}'. Choose from: {', '.join(ENGINES)}") from None
    return engine_class(**options)


__all__ = [
    "ENGINES", "Engine", "EngineError", "FallbackEngine", "PythonEngine", "UiPathEngine",
    "get_engine",
]
