# OpenSargasso

Free, open sargassum monitoring for the Caribbean, starting with **Saint-Martin / Sint Maarten**.

It reads open satellite data once a day, flags floating sargassum, forecasts where it drifts over the next 7 days, and shows each beach's level from NOAA's Sargassum Inundation Risk: Low, Warning, Medium or High. The result is a static website in English, French and Dutch: **https://craftloopai.github.io/opensargasso/**. There is no server and no paid service.

> **Status: experimental.** Live since 14 October 2026, updated every day from NOAA data. The pipeline also runs on synthetic sample data and has unit tests. Beach levels come from NOAA's Sargassum Inundation Risk, which beat our own drift forecast in a backtest ([docs/CALIBRATION.md](docs/CALIBRATION.md)). See [Status](#status).

## Quick start

The pipeline needs only Python 3.11+. The tests need pytest (`pip install pytest`).

```bash
python -m pytest                                            # run the tests
python -m pipeline.run --region sxm --sample --no-history   # build site/data/latest.json from sample inputs
python -m pipeline.serve --open                             # open the site; it reloads when a file changes
```

`pipeline.serve` uses port 8000, or the next free port if that one is taken, and prints the address. The page reloads by itself whenever a file under `site/` changes, including new data, and nothing is cached. Leave it running and, in a second terminal:

```bash
python -m pipeline.run --region sxm --no-history            # live data (needs internet); the page reloads when it is done
python -m pipeline.serve --lan                              # also reachable from a phone on the same Wi-Fi
```

`--no-history` keeps local runs from rewriting the day's history file, which the daily job commits. `site/data/latest.json` itself is not stored in git. The sighting form posts to the live relay, which accepts only the published site; to test it locally, see [worker/README.md](worker/README.md).

On macOS with Python from python.org, run `Install Certificates.command` in the Python folder under Applications once. Otherwise live downloads fail with `CERTIFICATE_VERIFY_FAILED`.

## Put it online (GitHub Pages)

To run a copy for another island, follow [docs/RUN_YOUR_OWN.md](docs/RUN_YOUR_OWN.md). In short:

1. Push this folder to a GitHub repository.
2. In **Settings > Pages**, set **Source** to **GitHub Actions**.
3. In `site/config.js`, set `site` to the address the site is published at and `repo` to your `owner/repo`. The site takes sightings only at that address.
4. In **Actions**, run **Daily update** once by hand. After that it runs every day at 07:23 UTC, and again at 16:53 UTC when there is something new.
5. Create two issue labels: `sargassum-report` and `report-approved`.
6. Optional: deploy the sighting relay in `worker/` (free Cloudflare account) so visitors can report without a GitHub account. See [worker/README.md](worker/README.md).

## How it works

```
NOAA / USF open data ──> pipeline (Python) ──> site/data/*.json ──> static site (Leaflet)
                              ^
        approved GitHub issue ┘  (citizen sightings, from the issue form or the site's form via worker/)
```

| Step | Module | What it does |
|---|---|---|
| Fetch | `pipeline/erddap.py`, `sources.py`, `landmask.py` | Downloads the AFAI satellite index, surface currents and the GFS wind forecast as CSV, and reads the stored coastline land mask |
| Detect | `pipeline/detect.py` | Flags pixels whose AFAI stands out above the local background |
| Drift | `pipeline/drift.py` | Moves particles with currents and wind for 7 days; they stop at land |
| Beach levels | `pipeline/sir.py`, `risk.py`, `run.py` | Takes NOAA SIR for the coast nearest each beach; the drift model's particle counts within 50 km are the fallback. A recent sighting raises its beach's level |
| Publish | `pipeline/run.py` | Writes `latest.json`, deployed with the site, and a small daily history file, committed to the repository |
| Sightings | `pipeline/reports.py`, `worker/` | The site's form posts to a small Cloudflare Worker that opens a GitHub issue; an approved issue becomes a point in `reports.geojson` |

More detail: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md), [docs/ROADMAP.md](docs/ROADMAP.md).

## Status

| Part | State |
|---|---|
| Pipeline logic (detect, drift, risk, reports) | Unit tested, runs on sample data |
| Dataset IDs (AFAI, currents, land mask) | Checked against the NOAA servers in October 2026 |
| Live download | Works. First run 12 October 2026: AFAI 1 day old, currents 2 days old. Response formats pinned by `tests/fixtures/` |
| Daily update | Runs on GitHub Actions every day at 07:23 UTC (since 21 October 2026; 11:23 UTC from 14 October), after the night's satellite image, and deploys the site to GitHub Pages. Each run commits only the day's small history file; `latest.json` goes to the site, not into git. A second run at 16:53 UTC goes ahead when NOAA has posted a newer satellite image or SIR report since (each day's report comes out the next afternoon, 13:09 to 16:08 UTC in October 2026) or the first run had no fresh wind forecast (20 October 2026). GitHub started the scheduled runs 2 to 6 hours late from 15 to 20 October 2026, so the times are approximate |
| Land mask | OpenStreetMap coastline in 220 m cells, stored in `regions/land/` (13 October 2026). Simpson Bay Lagoon, Oyster Pond and Pinel are resolved, and the daily run needs no land download (3 seconds instead of 80) |
| Detection | AFAI at full resolution (0.015 degrees, about 1.6 km) since 13 October 2026. Pixels that touch land are skipped (Tintamarre was flagged as sargassum), and so are pixels within about 3 km of land the AFAI product masked, where coastal glare looks like algae. Real mats that close to the coast are missed. Since 20 October 2026 each detection is dated from the seven daily images behind the 7-day composite, and the map draws those seen 3 to 6 days before the image date in gray (on 19 October 2026, 60% of detections were that old). The drift forecast still starts them all on the image date: starting each from the day it was seen did no better in the backtest (22 October 2026, docs/CALIBRATION.md) |
| Currents | NOAA AOML geostrophic currents, 1 to 2 days old in October 2026. Kept after a comparison with SMOC total currents via Open-Meteo (13 October 2026); see `docs/DATA_SOURCES.md` |
| Wind | NOAA GFS 10 m wind forecast (0.5 degrees, every 3 hours) from the satellite date to the end of the newest forecast, since 13 October 2026. Served by UCAR Unidata's THREDDS server, which decodes GFS independently, then PacIOOS (University of Hawaii), then NOAA PFEG's copy of PacIOOS, since 15 October 2026: NOAA's servers refused GitHub's runners on two of three days, and on 15 October PacIOOS timed out from GitHub on two of four tries while UCAR answered every time. When all fail, the last good forecast is reused while it covers at least a day, and the second run at 16:53 UTC tries again on a new runner; the region's constant trade wind is the last resort |
| Beach levels | NOAA SIR, latest report carried forward over the week, days 4 to 7 marked less certain (13 October 2026). The drift model's thresholds (50 km: 44, 107, 159, refitted for full resolution) were fitted against SIR and are the fallback. Not yet checked against sightings. See `docs/CALIBRATION.md`. Since 12 November 2026 a sighting raises its beach's level to the amount seen on its day and the two after, because satellites cannot see sargassum on the beach: in the 7-day image of 7 November 2026, the satellite product had no data for 15 of the 25 sea pixels within 5 km of Maho Beach. Since 14 November 2026 the site warns when NOAA's newest report is more than 3 days old; normally it is 1 or 2 days old, but until the evening of 13 November 2026 the newest was from 9 November |
| Beach coordinates | Checked against OpenStreetMap on 13 October 2026. Each beach records the OSM feature its position comes from (`osm`); Cul-de-Sac, Marigot and Oyster Pond have no mapped beach and use the bay or place |
| Website | Four views since 15 October 2026 (beaches, learn, coastal managers, data and methods). The original three were viewed with live tiles in Chromium at desktop and phone width, light and dark, English and French, on 12 October 2026. Checked with scripted tests in Firefox 157 and WebKit 27.2 (the engine behind Safari) through Playwright on 13 October 2026: every view, day switching, CSV in English and French, dark theme, phone layout with touch. Not yet checked in Safari itself or on a real phone |
| Sighting form | Form on the site that needs no GitHub account, live since 14 October 2026, with a Cloudflare Worker relay and Turnstile spam check in `worker/`. A test report from the live site opened the expected GitHub issue (closed without publishing). The GitHub issue form remains for people with an account. Approving a sighting starts the daily update, so it shows within minutes (12 November 2026; not yet tried with a real sighting) |
| Health and bulletins | Health and safety panel relaying the French hydrogen sulfide levels (HCSP 2018, updated 2023), advice, emergency numbers and official contacts for both sides, and a panel of official sargassum bulletins and storm warning services; a storm banner appears when NHC reports an Atlantic storm within 1,500 km (15 October 2026). Text written from official sources, not yet reviewed by ARS or CPS |
| Map limits | Under the map, a permanent note that sargassum within about 3 km of the coast or under clouds does not show; a cloudy-week badge when clouds hid 20% or more of the sea within 150 km (in 2026 samples: about 1% in June and October, 23 to 51% from mid-July to mid-September); with a storm near, forecast days are marked less certain, and the drift is not drawn if no wind forecast was available (15 October 2026) |
| Translations | French and Dutch text written by the model, not yet reviewed by native speakers |

## Site views

| View | For | What it shows |
|---|---|---|
| Beaches | Public and visitors | Map with sargassum and drift, an 8-day outlook per beach, sightings, health and safety, official bulletins |
| Learn | Everyone, schools | What sargassum is, why there is so much since 2011, the season, storms, why it matters on the beach, what satellites miss and why forecasts are uncertain, with sources per section |
| Coastal managers | Governments and cleanup planners | Summary per side of the island, early-warning table sorted by urgency, CSV export |
| Data and methods | Researchers | Files and fields, example code, method with this run's settings, sources, citation, known limits |

All three read the same `site/data/` files; switching views needs no extra download.

## Add a region

Copy `regions/sxm.json`, change the bounding box, map view and beach list (with the OpenStreetMap feature behind each beach in `osm`), build a land mask with `python -m pipeline.landmask --region <id>`, then run `python -m pipeline.run --region <id>`. [docs/RUN_YOUR_OWN.md](docs/RUN_YOUR_OWN.md) has every step, including the workflows, the issue form and the text that still names Saint Martin. The Saint Martin box already covers Anguilla, Saint-Barthélemy, Saba, Sint Eustatius and Saint Kitts and Nevis, so those only need beaches added.

## Contributing

How to help, how sightings are reviewed and how to make a change: [CONTRIBUTING.md](CONTRIBUTING.md). Report security problems privately, as described in [SECURITY.md](SECURITY.md). To cite the project, use [CITATION.cff](CITATION.cff) or GitHub's "Cite this repository" button.

## License

Code: MIT ([LICENSE](LICENSE)). Data written to `site/data/`: CC BY 4.0. Font: Atkinson Hyperlegible Next, SIL Open Font License 1.1 ([site/fonts/OFL.txt](site/fonts/OFL.txt)). Map library: Leaflet 1.9.4, BSD 2-Clause ([site/vendor/leaflet/LICENSE](site/vendor/leaflet/LICENSE)). Land masks in `regions/land/`: ODbL, © OpenStreetMap contributors. Source data stays under its providers' terms, see [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md).

This is an experimental forecast. Do not use it as the only basis for health, safety or navigation decisions.
