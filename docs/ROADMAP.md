# Roadmap

What is done, with the month it was done, and what is next. What has been checked, and how, is in [STATUS.md](STATUS.md).

## Phase 1: Saint-Martin / Sint Maarten

Goal: a forecast local people can trust.

- [x] Run the live pipeline once and fix whatever the real responses break
- [x] Confirm the land mask dataset, or replace it with an OpenStreetMap coastline
- [x] Check beach coordinates against OpenStreetMap
- [x] Real wind: replace the constant trade wind with a forecast source
- [x] Decide on currents: keep geostrophic or move to HYCOM, based on data lag (kept geostrophic; see `docs/DATA_SOURCES.md`)
- [x] Calibrate against NOAA's Sargassum Inundation Risk and test SMOC currents (`docs/CALIBRATION.md`): beach levels now come from SIR, SMOC did not help
- [x] Sighting form that does not need a GitHub account (live since 14 October 2026, relay in `worker/`)
- [x] Views for visitors, schools, coastal managers and researchers, with health and safety advice, official bulletins and a storm banner (October 2026)
- [x] A sighting from the beach raises its beach's level for three days, and the outlook says next to the levels that satellites cannot see the beach (November 2026)
- [x] Warn when NOAA's newest report is more than 3 days old (November 2026)
- [x] Call the drift a scenario, not a forecast, since it did no better than persistence in the backtest (December 2026)
- [x] Messages as text instead of boxes, in a new design (December 2026)
- [ ] Check beach levels against citizen sightings once there are some
- [ ] Find local partners for sightings and validation (nature foundations, the Réserve Naturelle, hotels, dive shops)
- [ ] Review of the French and Dutch text by native speakers
- [ ] Review of the health text by the health authorities (ARS on the French side, CPS on the Dutch side)
- [ ] Check the site in Safari and on a real phone
- [ ] Repeat the calibration at the start of the 2027 season

## An open project

Goal: governments and others can use, copy and improve it without depending on one person.

- [x] Security policy with private reporting, citation file, issue forms for problems and ideas, contributing guide (December 2026)
- [x] A guide to run your own copy, and a fork that is not set up takes no sightings (December 2026)
- [x] The region a copy publishes is named once, in `regions/default.txt`, and text that only applies to one island lives in its region file (December 2026)
- [x] GitHub Actions pinned to exact commits, a second deploy attempt when GitHub's Pages service fails, the site deployed when its files change, and the update started every two hours, by GitHub's schedule and by a timer on Cloudflare, since GitHub skips most of its own start times (December 2026)
- [ ] Code of conduct, once there is a contact address for reports

## Phase 2: neighboring islands

Anguilla, Saint-Barthélemy, Saba, Sint Eustatius, Saint Kitts and Nevis. The Saint Martin bounding box already covers them, and the text that only applies to one island lives in its region file, so the work is adding beaches, local text and a region picker on the site.

- [ ] One region file per island, or one file with island groups
- [ ] Region picker and per-island pages
- [ ] Alerts by email or messaging when a beach is rated Medium or higher
- [ ] Weekly summary per island

## Phase 3: wider Caribbean

- [ ] Tile the pipeline over several boxes so no single request gets too large
- [ ] Spanish and Papiamento
- [ ] Higher resolution detection near shore from Sentinel-2 and Sentinel-3
- [ ] Forecast uncertainty: run several windage values and show a range, once the drift model shows skill (`docs/CALIBRATION.md`)
- [ ] Public API documentation and long-term history with seasonal charts
