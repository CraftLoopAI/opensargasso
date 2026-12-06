# Contributing

Thanks for helping. Three easy ways in:

- **Report sargassum** with the form on the site or the issue form. That is real validation data.
- **Fix a beach.** Each beach in `regions/*.json` names the OpenStreetMap feature its position comes from (`osm`). If OSM is wrong or a beach is missing, fix it in OpenStreetMap first, then update the region file in a pull request. Keep the issue form's beach list identical; a test checks it.
- **Translate.** Add a language block to `site/i18n.js` with the same keys.

For code: keep the pipeline free of third-party dependencies, add a test for every change, and run `python -m pytest` before opening a pull request (and `node --test worker/` if you change the sighting relay). State plainly in the pull request what you ran and what you did not.

The workflows in `.github/workflows/` pin each GitHub Action to an exact commit, with its version in a comment, so a changed or compromised release cannot slip in. To update one, take the commit of the new release tag (`gh api repos/actions/checkout/commits/v7.0.1 -q .sha`), read its release notes, and change the commit and the comment together.
