"""Turning results into text a person can read (used by the web app, reusable anywhere)."""

from .participants import ERROR


def format_issues(issues, people):
    """Markdown summary of validation issues. `people` = how many certificates can be made."""
    if not issues:
        return f"Validation passed: {people} people are ready, no problems found."
    errors = sum(1 for i in issues if i.level == ERROR)
    warnings = len(issues) - errors
    lines = [
        f"Found {errors} error(s) and {warnings} warning(s). "
        f"{people} certificate(s) can be made."
    ]
    for issue in issues:
        where = f"row {issue.row}" if issue.row else "whole file"
        lines.append(f"- **{issue.level.capitalize()}** ({where}): {issue.message}")
    lines.append("")
    lines.append("Warnings are handled automatically (file names cleaned, duplicates numbered). "
                 "Rows with a blank name are skipped.")
    return "\n".join(lines)


def format_blocking(issues):
    lines = ["I can't continue until these are fixed:"]
    lines += [f"- {i.message}" for i in issues if i.level == ERROR and i.row == 0]
    return "\n".join(lines)


def format_result(result, dry_run=False, label=None):
    made, failed = len(result.generated), len(result.failed)
    label = label or ("Dry run" if dry_run else "Done")
    lines = [f"{label}: **{made} generated, {failed} failed**. Made with {result.engine_used}."]
    for item in result.failed[:20]:
        lines.append(f"- Failed: {item['name']}: {item['error']}")
    if len(result.failed) > 20:
        lines.append(f"- ... and {len(result.failed) - 20} more (see status.csv)")
    lines.append(f"Job folder: `{result.job.root}`")
    return "\n".join(lines)


def result_rows(result):
    """Rows for a results table: name, status, details."""
    return [[r["name"], r["status"], r["error"]] for r in result.results]
