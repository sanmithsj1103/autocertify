# Starter issues for the public launch

Create these as GitHub issues in launch week. `[good first issue]` ones are small and well
bounded. Each has acceptance criteria so a newcomer knows when they are done.

## 1. Remove old job folders: `autocertify clean` [good first issue]
Job folders pile up under `jobs/`. Add `autocertify clean --older-than-days N [--dry-run]`.
- Deletes job folders older than N days; `--dry-run` only lists them
- Refuses to delete anything that is not a job folder (no `job.json`)
- Tests cover old, new and non-job folders

## 2. Make the maximum name length configurable [good first issue]
`MAX_NAME_LENGTH` is fixed at 40. Read an optional `AUTOCERTIFY_MAX_NAME_LENGTH` from the
environment, document it in `.env.example`, and test it.

## 3. Translate the README [docs, good first issue]
Add `README.<language>.md` (Hindi, Kannada, Spanish...) and link it from the README.

## 4. Width-aware font shrinking for long names [enhancement]
The current rule shrinks by character count, so very long names can still wrap on picture
templates. Compute the shrink from the real width of the text box.
- A 50-character name fits on one line for the sample picture template
- Short names keep their size
- Unit tests for the calculation

## 5. Different templates for different roles [enhancement]
Let the `Role` column choose the template (participant, winner, volunteer).
- The app accepts several templates, each tagged with a role
- A warning when a person's role has no template
- Per-person template choice is recorded in `status.csv`

## 6. Saved chat history [enhancement]
Keep the conversation between runs (SQLite), with a "clear history" button.

## 7. Google Drive upload [enhancement]
Upload the certificates to a Drive folder and show the link. Credentials stay out of the repo.

## 8. A mode with no Office needed for picture templates [enhancement]
Draw the name on the picture directly with Pillow, so picture templates work on any computer
without Word, PowerPoint or LibreOffice.

## 9. Docker image [enhancement]
A Dockerfile that runs the web app with LibreOffice as the converter, plus a README section.

## 10. Verification codes on certificates [enhancement]
Support a `{{CERT_ID}}` placeholder that is filled with a unique, hard-to-guess ID, and write
the IDs to `status.csv`. (A QR code for the ID can be a follow-up.)

## 11. OpenDocument templates (.odt, .odp) [enhancement]
Add a template class for LibreOffice's own formats.

## 12. Thumbnail gallery of results [enhancement]
Show small previews of every generated certificate in the web app.
