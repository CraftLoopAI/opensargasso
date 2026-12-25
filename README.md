# OpenSargasso

Free, open sargassum monitoring for the Caribbean, starting with **Saint-Martin / Sint Maarten**: **https://craftloopai.github.io/opensargasso/**

Once a day it reads open satellite data, shows each beach's level from NOAA's Sargassum Inundation Risk (Low, Warning, Medium or High), maps the sargassum seen at sea with a 7-day drift scenario from an experimental model, and adds sightings from people on the beach. The site is in English, French and Dutch. There is no server and no paid service.

> **Experimental.** Live since 14 October 2026 and updated every day from NOAA data. Beach levels come from NOAA's Sargassum Inundation Risk, which beat our own drift forecast in a backtest ([docs/CALIBRATION.md](docs/CALIBRATION.md)). Do not use it as the only basis for health, safety or navigation decisions. What has been checked, and what has not: [docs/STATUS.md](docs/STATUS.md).

## What the site shows

| View | For | What it shows |
|---|---|---|
| Beaches | Public and visitors | Map with sargassum and drift, an 8-day outlook per beach, sightings, health and safety, official bulletins |
| Learn | Everyone, schools | What sargassum is, why there is so much since 2011, the season, storms, why it matters on the beach, what satellites miss and why forecasts are uncertain, with sources per section |
| Coastal managers | Governments and cleanup planners | Summary per side of the island, early-warning table sorted by urgency, CSV export |
| Data and methods | Researchers | Files and fields, example code, method with this run's settings, sources, citation, known limits |

All four read the same `site/data/` files; switching views needs no extra download.

## Use the data

The files behind the site are open under CC BY 4.0 and change every day:

| File | What it holds |
|---|---|
| [`data/latest.json`](https://craftloopai.github.io/opensargasso/data/latest.json) | Today's detections, the 8-day particle forecast and the level for each beach |
| [`data/reports.geojson`](https://craftloopai.github.io/opensargasso/data/reports.geojson) | Approved sightings from the beach, as GeoJSON points |
| [`data/history/index.json`](https://craftloopai.github.io/opensargasso/data/history/index.json) | The days that have a summary; each day's file holds the satellite date, pixels flagged and beach levels |

The site's Data and methods view describes every field and has example code, and the Coastal managers view exports the outlook as CSV. To cite the project, use [CITATION.cff](CITATION.cff) or GitHub's "Cite this repository" button.

## Run your own copy

A government, a university or a community group can run the same site for its own coast. [docs/RUN_YOUR_OWN.md](docs/RUN_YOUR_OWN.md) has every step, including the region file, its text in every language and the issue form. In short:

1. Push this folder to a GitHub repository.
2. Copy `regions/sxm.json` to `regions/<id>.json` and change the bounding box, map view, beach list (with the OpenStreetMap feature behind each beach in `osm`) and the text that only applies to your island. Put `<id>` in `regions/default.txt`, and build a land mask with `python -m pipeline.landmask`.
3. In **Settings > Pages**, set **Source** to **GitHub Actions**.
4. In `site/config.js`, set `site` to the address the site is published at and `repo` to your `owner/repo`. The site takes sightings only at that address.
5. In **Actions**, run **Daily update** once by hand. After that it starts every two hours and goes ahead when NOAA has posted something new, and it runs whenever you push a change to the site's files.
6. Create two issue labels: `sargassum-report` and `report-approved`.
7. Optional: deploy the sighting relay in `worker/` (free Cloudflare account) so visitors can report without a GitHub account. Its timer also starts the daily update on time, which GitHub's own schedule often does not. See [worker/README.md](worker/README.md).

The Saint Martin box already covers Anguilla, Saint-Barthélemy, Saba, Sint Eustatius and Saint Kitts and Nevis, so those only need beaches added.

## Quick start

To work on the code. The pipeline needs only Python 3.11+. The tests need pytest (`pip install pytest`).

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

More detail: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md), [docs/CALIBRATION.md](docs/CALIBRATION.md), [docs/STATUS.md](docs/STATUS.md), [docs/ROADMAP.md](docs/ROADMAP.md).

## Contributing

How to help, how sightings are reviewed and how to make a change: [CONTRIBUTING.md](CONTRIBUTING.md). Report security problems privately, as described in [SECURITY.md](SECURITY.md).

## License

Code: MIT ([LICENSE](LICENSE)). Data written to `site/data/`: CC BY 4.0. Font: Atkinson Hyperlegible Next, SIL Open Font License 1.1 ([site/fonts/OFL.txt](site/fonts/OFL.txt)). Map library: Leaflet 1.9.4, BSD 2-Clause ([site/vendor/leaflet/LICENSE](site/vendor/leaflet/LICENSE)). Land masks in `regions/land/`: ODbL, © OpenStreetMap contributors. Source data stays under its providers' terms, see [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md).
