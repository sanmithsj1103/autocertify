"""Microsoft PowerPoint, driven through Windows COM (needs PowerPoint and pywin32)."""

import logging

from .base import Converter
from .word import com_app_installed

logger = logging.getLogger(__name__)

PP_SAVE_AS_PDF = 32


class PowerPointConverter(Converter):
    key = "powerpoint"
    name = "Microsoft PowerPoint"
    suffixes = (".pptx",)

    def available(self):
        return com_app_installed("PowerPoint.Application")

    def convert_many(self, pairs):
        import pythoncom
        import win32com.client

        failures = {}
        pythoncom.CoInitialize()
        app = None
        try:
            app = win32com.client.DispatchEx("PowerPoint.Application")
            for source, destination in pairs:
                presentation = None
                try:
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    # PowerPoint cannot be hidden, but it can open a file without a window.
                    presentation = app.Presentations.Open(
                        str(source.resolve()), ReadOnly=True, WithWindow=False
                    )
                    presentation.SaveAs(str(destination.resolve()), PP_SAVE_AS_PDF)
                except Exception as error:
                    logger.warning("PowerPoint failed on %s: %s", source.name, error)
                    failures[source] = f"PowerPoint could not convert this file: {error}"
                finally:
                    if presentation is not None:
                        presentation.Close()
        finally:
            if app is not None:
                app.Quit()
            pythoncom.CoUninitialize()
        return failures
