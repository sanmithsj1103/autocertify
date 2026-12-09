"""Turning PDFs into the files the user receives: PDF copies, PNG images, and a ZIP."""

import csv
import logging
import shutil
import zipfile
from pathlib import Path

import pypdfium2 as pdfium

from .templates.base import find_placeholders

logger = logging.getLogger(__name__)

STATUS_FIELDS = ["file_base", "name", "email", "status", "error", "file"]
GENERATED = "generated"
FAILED = "failed"


def pdf_to_png(pdf_path, png_path, dpi=150):
    """Render the first page of a PDF as a PNG image."""
    pdf = pdfium.PdfDocument(str(pdf_path))
    try:
        if len(pdf) > 1:
            logger.warning("%s has %d pages; only page 1 is used", pdf_path.name, len(pdf))
        image = pdf[0].render(scale=dpi / 72).to_pil()  # PDF units are 1/72 inch
        image.save(str(png_path))
    finally:
        pdf.close()


def pdf_placeholders(pdf_path):
    """The {{PLACEHOLDER}} names that are still visible as text on page 1 of a PDF."""
    pdf = pdfium.PdfDocument(str(pdf_path))
    try:
        page = pdf[0]
        text_page = page.get_textpage()
        try:
            text = text_page.get_text_range()
        finally:
            text_page.close()
            page.close()
    finally:
        pdf.close()
    return find_placeholders(text)


def name_placeholder_left(pdf_path):
    """True if the PDF still shows {{NAME}}. If its text cannot be read, we give it the benefit
    of the doubt (a certificate drawn as a picture has no text to read)."""
    try:
        return "name" in pdf_placeholders(pdf_path)
    except Exception:
        logger.debug("Could not read the text of %s", pdf_path, exc_info=True)
        return False


def finalize(job, rows, engine_status, fmt):
    """Combine participant rows with what the engine reported, and make the final files.

    Returns a list of dicts with the STATUS_FIELDS keys and writes status.csv.
    """
    results = []
    for row in rows:
        base = row["file_base"]
        result = {
            "file_base": base,
            "name": row.get("name", ""),
            "email": row.get("email", ""),
            "status": FAILED,
            "error": "",
            "file": "",
        }
        status, error = engine_status.get(base, ("", "The engine did not report on this person"))
        pdf = job.pdf_dir / f"{base}.pdf"
        if status != "ok":
            result["error"] = error or "The engine reported a failure"
        elif not pdf.exists():
            result["error"] = "The engine said ok but no PDF was found"
        elif name_placeholder_left(pdf):
            result["error"] = "The PDF still shows {{NAME}}: the name was not filled in"
        else:
            try:
                if fmt in ("png", "jpg"):
                    target = job.final_dir / f"{base}.{fmt}"
                    pdf_to_png(pdf, target)  # Pillow picks the image type from the file extension
                else:
                    target = job.final_dir / f"{base}.pdf"
                    shutil.copyfile(pdf, target)
                result.update(status=GENERATED, file=str(target))
            except Exception as error:
                logger.exception("Could not finish %s", base)
                result["error"] = f"Could not create the {fmt.upper()} file: {error}"
        logger.info("%s: %s %s", base, result["status"], result["error"])
        results.append(result)
    write_status(job, results)
    return results


def write_status(job, results):
    with open(job.status_path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=STATUS_FIELDS)
        writer.writeheader()
        writer.writerows(results)


def make_zip(job, results):
    """Zip every generated file plus status.csv. Returns the path of the ZIP."""
    zip_path = job.root / "certificates.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for result in results:
            if result["status"] == GENERATED:
                archive.write(result["file"], arcname=Path(result["file"]).name)
        archive.write(job.status_path, arcname="status.csv")
    return zip_path
