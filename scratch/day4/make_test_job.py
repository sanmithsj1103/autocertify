"""Create a job folder WITHOUT running any engine, so you can run the UiPath robot on it from
Studio and watch what it does.

Usage:  python scratch/day4/make_test_job.py [template] [participants] [--prefill]
Prints the job folder path. Put that path into the robot's in_JobFolder argument.
"""

import sys

from autocertify.core.engines.common import fill_templates
from autocertify.core.jobs import create_job
from autocertify.core.participants import load_participants, prepare_rows
from autocertify.core.templates import load_template


def make_test_job(template, participants, prefill=False, jobs_dir="jobs"):
    rows = prepare_rows(load_participants(participants))
    job = create_job(jobs_dir, template, rows, mode="manual_test")
    if prefill:
        fill_templates(job, rows, load_template(job.template_path))
    return job


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    template = args[0] if args else "samples/template_basic.docx"
    participants = args[1] if len(args) > 1 else "samples/participants_clean.csv"
    job = make_test_job(template, participants, prefill="--prefill" in sys.argv)
    print(job.root.as_posix())
