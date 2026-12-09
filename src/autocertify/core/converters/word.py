"""Microsoft Word, driven through Windows COM (needs Word and the pywin32 package)."""

import importlib.util
import logging
import sys

from .base import Converter

logger = logging.getLogger(__name__)

WD_FORMAT_PDF = 17


def com_app_installed(prog_id):
    """True if Windows knows an application with this COM name (for example 'Word.Application')."""
    if sys.platform != "win32":
        return False
    import winreg

    try:
        winreg.CloseKey(winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, prog_id))
    except OSError:
        return False
    return importlib.util.find_spec("win32com") is not None


class WordConverter(Converter):
    key = "word"
    name = "Microsoft Word"
    suffixes = (".docx",)

    def available(self):
        return com_app_installed("Word.Application")

    def convert_many(self, pairs):
        import pythoncom
        import win32com.client

        failures = {}
        pythoncom.CoInitialize()  # COM must be started in every thread (Gradio uses threads)
        app = None
        try:
            app = win32com.client.DispatchEx("Word.Application")  # a fresh, private Word
            app.Visible = False
            app.DisplayAlerts = 0
            for source, destination in pairs:
                document = None
                try:
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    document = app.Documents.Open(str(source.resolve()), ReadOnly=True)
                    document.SaveAs(str(destination.resolve()), FileFormat=WD_FORMAT_PDF)
                except Exception as error:  # one bad file must not stop the batch
                    logger.warning("Word failed on %s: %s", source.name, error)
                    failures[source] = f"Word could not convert this file: {error}"
                finally:
                    if document is not None:
                        document.Close(False)
        finally:
            if app is not None:
                app.Quit()
            pythoncom.CoUninitialize()
        return failures
