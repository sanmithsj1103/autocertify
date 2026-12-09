"""Check which converters work on this computer, and try each one for real.

Run from the project root:  python scratch/day3/try_converters.py
"""

import shutil
from pathlib import Path

from autocertify.core.converters import all_converters
from autocertify.core.templates import load_template

SAMPLES = Path("samples")
OUT = Path("scratch/day3/converter_test")
shutil.rmtree(OUT, ignore_errors=True)
OUT.mkdir(parents=True)

values = {"name": "Priya Nair", "role": "Winner", "event": "Hack 2026"}
for template_name in ("template_basic.docx", "template_basic.pptx"):
    suffix = Path(template_name).suffix
    filled = OUT / f"filled{suffix}"
    load_template(SAMPLES / template_name).fill(values, filled)
    print(f"\n== {template_name} ==")
    for converter in all_converters():
        if suffix not in converter.suffixes:
            continue
        if not converter.available():
            print(f"  {converter.name}: not available on this computer")
            continue
        target = OUT / f"{converter.key}_{filled.stem}_{suffix[1:]}.pdf"
        failures = converter.convert_many([(filled, target)])
        if failures or not target.exists():
            print(f"  {converter.name}: FAILED  {failures}")
        else:
            print(f"  {converter.name}: ok -> {target}")
