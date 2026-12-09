from autocertify.core.jobs import create_job
from autocertify.core.participants import load_participants, prepare_rows

rows = prepare_rows(load_participants("samples/participants_clean.csv"))
job = create_job("jobs", "samples/template_basic.docx", rows, output_format="pdf")
print("Created:", job.root)
