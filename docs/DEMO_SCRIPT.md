# Demo script (about 5 minutes)

## The day before
- [ ] `autocertify doctor` is clean (Word, PowerPoint, UiPath robot found).
- [ ] Run the whole demo once, end to end, on the machine you will present from.
- [ ] Publish the latest robot version, and run one UiPath job so UiPath is "warm" (the first run
  after a restart is slow).
- [ ] `.env` has your **test** email account; test mode works and the mail arrives.
- [ ] Record the **backup video** (below). Copy it to a USB stick and to the cloud.
- [ ] Charge the laptop, close Word/PowerPoint/Outlook windows, turn off notifications.

## Files (all fake data)
`samples/template_basic.pptx`, `samples/template_image.png`, `samples/image_settings.json`,
`samples/participants_with_issues.csv`, `samples/participants_clean.csv`.

## Steps
| # | You do | You say |
|---|---|---|
| 1 | `autocertify run`, upload `template_image.png` and `participants_with_issues.csv` | "A user uploads a certificate picture and a participant list." |
| 2 | Click where the name should go | "For a picture there is no text to replace, so you click where the name goes." |
| 3 | Type `validate` | "Before anything is made it checks the list: a duplicate, a name too long for the layout, characters not allowed in file names, a bad email, a blank row." |
| 4 | Type `dry run` | "A dry run makes one sample so mistakes are caught before 200 certificates are made." |
| 5 | Choose engine **UiPath**, type `generate as png` | "The chat command and the radio button stay in step. This time a UiPath robot does the work." |
| 6 | Show the results table, then `download zip` | "Generated and failed counts, one file per person, and a ZIP." |
| 7 | Type `send email` (test mode) | "Email is in test mode: two certificates to my own inbox. For everyone it asks for a confirmation first." |
| 8 | Show the inbox | "Each person gets their own certificate attached." |
| 9 | Show a job folder: `status.csv`, `log.txt`, `engine_status.csv` | "Python and the robot only talk through files in this folder. Python checks the robot's work instead of trusting it." |
| 10 | `autocertify doctor` | "A health check for anyone who installs it." |

## If something goes wrong
| Problem | Do this |
|---|---|
| The robot is slow or fails | The app falls back to Python and says so in the chat. Carry on. |
| Word or PowerPoint will not open | `--converter libreoffice` (or install LibreOffice beforehand as the safety net) |
| No internet | The usual commands work offline. Only free-text commands and email need it. |
| Email fails | Skip it; show `email_log.csv` and the backup video |
| The app will not start | Play the backup video |

## Backup video
Windows: press **Win + Alt + R** (Xbox Game Bar) to start and stop a screen recording; the file
lands in `Videos\Captures`. Follow the steps above once, calmly, with the mouse slow and visible.
Keep it under 4 minutes.

## Questions to be ready for
- Why a Python engine **and** a UiPath engine? (The Python one is the reference and the safety
  net; UiPath is the RPA part of the project. Both pass the same contract tests.)
- Why does Python check the robot's output? (A robot saying "ok" is not evidence.)
- Where does participant data go? (Nowhere, apart from the emails you send. The language model only
  sees the sentence you type.)
- What would you do next? (`docs/SEED_ISSUES.md`.)
