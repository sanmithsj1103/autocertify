# Security policy

## Reporting a vulnerability

Please **do not open a public issue** for a security problem.

Use GitHub's private reporting: on the repository page choose **Security**, then **Report a
vulnerability**. Include what you found, how to reproduce it, and what you think the impact is.

This is a volunteer project, so replies are best effort. You can expect an acknowledgement within
about a week, and we will tell you when a fix is released.

## Supported versions

Only the latest release is supported while the project is in alpha.

## What AutoCertify protects

- Participant data stays on your computer. It leaves only in emails that **you** ask it to send.
- The optional language model sees only the sentence you type, never participant data.
- Email passwords and API keys belong in `.env`, which is excluded from Git.
- Spreadsheet cells that could run as formulas are defused in the files AutoCertify writes.

If you find a way around any of these, we want to know.
