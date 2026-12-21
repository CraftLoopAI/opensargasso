# Security

## Report a problem privately

Report security problems through GitHub: open the repository's **Security** tab and choose **Report a vulnerability**. Only the maintainers see the report. Please do not open a public issue for a security problem.

Examples of what to report:

- **The sighting relay** (`worker/`): a way around its spam check or its checks on the fields, or a way to reach the GitHub token it holds.
- **The workflows** (`.github/workflows/`): a way to make them run commands or code from an issue, a sighting or a pull request.
- **The site**: a way to run script in a visitor's browser, for example through a sighting's note or a published data file.
- **A secret** in the repository or its history.

A wrong beach level, date or text is not a security problem. Open an ordinary issue for it.

## What happens next

This is a volunteer project, so there is no promised response time. A maintainer replies in the report, and confirmed problems are fixed before other work. Say in the report whether you want to be credited when the fix is published.

## What is covered

- The `main` branch and the site it publishes, https://craftloopai.github.io/opensargasso/. There are no releases; fixes go to `main`.
- The sighting relay this project runs. Its secrets, the GitHub token and the Turnstile key, are kept in Cloudflare, never in the repository, and the token is set up with access to this repository's issues only ([worker/README.md](worker/README.md)).

Copies of the project run by others are maintained by them. If you find a problem in this code through a copy, report it here as well.
