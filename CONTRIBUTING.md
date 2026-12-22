# Contributing

Thanks for helping. OpenSargasso is meant for residents, visitors, coastal managers and researchers, and anyone can improve it.

## Ways to help

- **Report sargassum** with the form on the site or the issue form. Sightings are the only check on what actually reaches the beach, so they matter most.
- **Report a problem or suggest an idea** with the issue forms: **Something is wrong** or **Idea**.
- **Fix a beach.** Each beach in `regions/*.json` names the OpenStreetMap feature its position comes from (`osm`). If OpenStreetMap is wrong or a beach is missing, fix it in OpenStreetMap first, then update the region file in a pull request. Keep the issue form's beach list identical; a test checks it.
- **Review a translation.** The French and Dutch text has not been reviewed by native speakers yet. Corrections to `site/i18n.js`, `site/learn.js` and the `text` and `learn` blocks in `regions/*.json` are welcome, as is a new language: add a block with the same keys in each.
- **Review the health text.** It is written from official sources (see the health panel and `site/learn.js`) but has not been reviewed by a health authority.
- **Run a copy for another island:** see [docs/RUN_YOUR_OWN.md](docs/RUN_YOUR_OWN.md).

## How sightings are reviewed

A sighting arrives as a GitHub issue labeled `sargassum-report`. A maintainer with write access checks that the place, date and amount are plausible and that the note contains nothing personal or offensive, then adds `report-approved`. A workflow publishes it and updates the site; a report it cannot publish gets a comment with the reason. Approved sightings, notes included, are public. Close a report you do not approve without the label.

## Making a change

You need Python 3.11 or newer, and Node.js for the sighting relay's tests.

```bash
pip install pytest
python -m pytest                                            # all tests
node --test worker/                                         # the relay's tests, if you change worker/
python -m pipeline.run --region sxm --sample --no-history   # a run on sample data
python -m pipeline.serve --open                             # the site on your computer
```

- One change per pull request, with a test for every change to the pipeline.
- For a change to the site, look at it in a browser at desktop and phone width, in the light and dark theme, and in every language.
- Say plainly in the pull request what you ran and what you did not.
- Keep the pipeline free of third-party packages: it uses only Python's standard library. Open an **Idea** issue before adding a dependency or a service that needs a key or payment.

## Writing

- Plain words and short sentences. American spelling in English, and no em dashes.
- Keep English, French and Dutch in step: a text changed in one language changes in all three.
- Facts need a source and a date. Health, safety and data claims come from official or published sources, linked where they appear. Say what has not been checked yet rather than leaving it out.

## Workflows

The workflows in `.github/workflows/` pin each GitHub Action to an exact commit, with its version in a comment, so a changed or compromised release cannot slip in. To update one, take the commit of the new release tag (`gh api repos/actions/checkout/commits/v7.0.1 -q .sha`), read its release notes, and change the commit and the comment together.

## Security and licenses

Report security problems privately, as described in [SECURITY.md](SECURITY.md), not in an issue.

Contributions are published under the repository's licenses: MIT for code and CC BY 4.0 for the data the site publishes (see the README's License section).
