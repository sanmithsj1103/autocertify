"""Run the same job through the Python engine and the UiPath robot, and compare.

Usage:  python scratch/day4/compare_engines.py [template] [participants] [--prefill]
"""

import sys

import pypdfium2 as pdfium

from autocertify.core.engines import EngineError, PythonEngine, UiPathEngine
from autocertify.core.pipeline import run_job


def page_text(pdf_path):
    pdf = pdfium.PdfDocument(str(pdf_path))
    try:
        text_page = pdf[0].get_textpage()
        try:
            return " ".join(text_page.get_text_range().split())
        finally:
            text_page.close()
    finally:
        pdf.close()


def describe(result, row):
    if row["status"] != "generated":
        return f"FAILED: {row['error'][:40]}"
    pdf = result.job.pdf_dir / f"{row['file_base']}.pdf"
    return "ok, name on page" if row["name"] in page_text(pdf) else "ok, but name not found in text"


def compare(template, participants, engines, jobs_dir="jobs"):
    """engines: {label: engine}. Returns {label: JobResult or error text}."""
    outcomes = {}
    for label, engine in engines.items():
        try:
            outcomes[label] = run_job(template, participants, jobs_dir=jobs_dir, engine=engine)
        except EngineError as error:
            outcomes[label] = str(error)
    return outcomes


def print_table(outcomes):
    labels = list(outcomes)
    people = next((r for r in outcomes.values() if not isinstance(r, str)), None)
    for label, result in outcomes.items():
        if isinstance(result, str):
            print(f"{label}: ENGINE ERROR: {result}")
    if people is None:
        return
    print(f"\n{'person':32}" + "".join(f"{label:34}" for label in labels))
    for row in people.results:
        line = f"{row['file_base'][:30]:32}"
        for label in labels:
            result = outcomes[label]
            if isinstance(result, str):
                line += f"{'-':34}"
                continue
            match = next((r for r in result.results if r["file_base"] == row["file_base"]), None)
            line += f"{describe(result, match) if match else 'missing':34}"
        print(line)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    template = args[0] if args else "samples/template_basic.docx"
    participants = args[1] if len(args) > 1 else "samples/participants_clean.csv"
    engines = {"python": PythonEngine(), "uipath": UiPathEngine(prefill="--prefill" in sys.argv)}
    print_table(compare(template, participants, engines))
