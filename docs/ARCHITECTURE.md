# Architecture

## Principles

- **Free to run.** GitHub Actions does the daily job, GitHub Pages hosts the site. No server, no database, no API keys.
- **No dependencies.** The pipeline uses only the Python standard library. ERDDAP serves grids as CSV, which removes the need for netCDF tooling.
- **Regions are data.** One JSON file per region holds the bounding box, beaches, tuning values and the text that only applies there, such as side names and official health levels. `regions/default.txt` names the region a copy publishes. Expanding means adding files, not code.
- **Fail visibly, degrade gently.** If the satellite fetch fails, the job fails and the site keeps yesterday's data with its date. If currents, wind or the land mask fail, the forecast still runs and says which fallback it used.

## Work tree

```
opensargasso/
├── regions/
│   ├── default.txt              the region this copy publishes, for the commands, workflows and tests
│   ├── sxm.json                 region config: bbox, map view, beaches, tuning, land mask file, local text
│   └── land/sxm.json            coastline land mask from OpenStreetMap (ODbL), see land/README.md
├── pipeline/
│   ├── erddap.py                ERDDAP CSV client and Grid type
│   ├── opendap.py               GFS wind from UCAR's THREDDS server as OPeNDAP text
│   ├── bulletins.py             newest USF outlook and nearby Atlantic storms (NHC), for the site
│   ├── landmask.py              coastline land mask: build from Overpass, load, is_land
│   ├── sources.py               dataset IDs and their verification status
│   ├── detect.py                AFAI formula and detection above local background
│   ├── drift.py                 particle seeding and advection
│   ├── risk.py                  particle counts and the drift model's levels per beach
│   ├── sir.py                   NOAA Sargassum Inundation Risk: the beach levels shown
│   ├── reports.py               GitHub issue -> GeoJSON sighting
│   ├── sample.py                synthetic inputs for offline runs and tests
│   ├── calibrate.py             backtest against NOAA SIR (docs/CALIBRATION.md)
│   ├── probe.py                 one request to each data source, to see which answer from GitHub's runners
│   ├── rerun.py                 whether a scheduled run goes ahead (the day's first, no fresh wind, or a newer image or SIR report)
│   ├── serve.py                 local server for development: free port, live reload, no caching
│   └── run.py                   command line entry point, writes site/data
├── site/
│   ├── index.html, style.css    page and theme (light and dark)
│   ├── app.js                   four views: beaches (map, outlook board, health, bulletins), learn, coastal managers (summary, table, CSV), data and methods
│   ├── i18n.js                  English, French, Dutch text
│   ├── learn.js                 Learn page content in the three languages, with sources per section
│   ├── config.js                GitHub repo for the report button, basemap tile server
│   ├── fonts/                   Atkinson Hyperlegible Next (SIL OFL 1.1), self-hosted
│   ├── vendor/leaflet/          Leaflet 1.9.4 (BSD 2-Clause), served with the site
│   └── data/
│       ├── latest.json          today's detections, forecast and beach risk (generated, not in git)
│       ├── reports.geojson      approved sightings
│       └── history/             one small file per day plus index.json
├── worker/                      sighting relay on Cloudflare: website form -> GitHub issue, and a timer that starts the daily update (README.md)
├── tests/test_pipeline.py       unit tests and an end-to-end sample run
├── .github/
│   ├── workflows/daily.yml      fetch, build, commit data, deploy Pages; started every two hours by its schedule and by the Worker's timer, goes ahead when there is something new
│   ├── workflows/probe.yml      run pipeline/probe.py on a GitHub runner, by hand
│   ├── workflows/tests.yml      tests on every push and pull request
│   ├── workflows/report.yml     publish a sighting when it is approved
│   └── ISSUE_TEMPLATE/sargassum-report.yml
└── docs/                        this file, DATA_SOURCES.md, CALIBRATION.md, STATUS.md (what has been checked), ROADMAP.md, RUN_YOUR_OWN.md (a copy for another island)
```

## Daily flow

1. **Fetch.** `erddap.fetch_grid` requests a bounding box as CSV or OPeNDAP text (`.asc`, a fifth of the size, same values), in the latitude order a source records, or ascending then descending when it records none. The 7-day AFAI composite and the seven daily images behind it are fetched as `.asc` (about 2 MB each for the `sxm` box), within three minutes for the daily images (`run.fetch_daily`). Timeouts, HTTP 429, 5xx and ERDDAP's "Currently unknown datasetID" (a dataset reloading) are retried after 20, 60 and 120 seconds; a server that answers 403 has blocked the runner and is skipped, and its reason is logged. The GFS wind is fetched as a 3-hourly series from the satellite date to the end of the newest forecast, from UCAR's THREDDS server (OPeNDAP text, `pipeline/opendap.py`), then PacIOOS, then NOAA PFEG's copy of PacIOOS, each within five minutes (`run.fetch_wind`). Each good forecast is kept between runs (Actions cache) and reused when both fail, as long as it covers at least a day; the drift uses the constant trade wind after its end. The job starts every two hours (since 23 December 2026; before that at 07:23 and 16:53 UTC). After the day's first run, a later one goes ahead only if that run had no fresh forecast, trying again on a new runner, or if NOAA has posted a newer satellite image or SIR report since; the image comes out overnight and the report the afternoon after each day (`pipeline/rerun.py`). The land mask is read from `regions/land/`, so it needs no download; a region without one falls back to ETOPO1 from ERDDAP, cached in `.cache/`.
2. **Detect.** AFAI is read at full resolution (0.015 degrees, about 1.6 km). The box is split into blocks of about 0.75 degrees. Each block's median AFAI is the background. A pixel is flagged when it exceeds the background by the threshold (0.0005 by default), unless its footprint touches land, because the AFAI product leaves small islands and part-land pixels unmasked and land vegetation reads as algae, or it lies within about 3 km (two pixels) of land the product masked, where coastal glare raises AFAI. The composite keeps each pixel's highest value of the week, so each detection is dated by the daily image that has the same value (`detect.seen_days`; the newest day when several do). If a daily image is missing, no detection is dated.
3. **Seed.** Each flagged pixel becomes one to three particles, capped at 10,000. When the cap applies, each particle stands for several seeds and the counts are weighted (`particle_weight`).
4. **Drift.** Every 3 hours a particle moves with the surface current plus 2 % of the GFS wind at that hour (the nearest 3-hourly step), plus a small random step. It stops when it reaches land or leaves the box.
5. **Grade.** Each beach takes the latest NOAA SIR level of its nearest coastal segment, for every day of the outlook (a backtest showed this beats the drift forecast; see `CALIBRATION.md`). The drift model also grades each beach from the particles within 50 km, weighted for the particle cap (44 or more is Warning, 107 Medium, 159 High); those levels are kept and fill in where SIR has none.
6. **Publish.** `latest.json` is rewritten and a history file is added (date, AFAI time, SIR date, detections, each beach's levels and where they came from). The history file is committed and the site is deployed to GitHub Pages with `latest.json` in it. If GitHub's Pages service fails, the deploy is tried once more two minutes later; it failed on 24, 25 and 27 November 2026, and each time the site stayed a run behind. Besides the schedule, a push that changes the site's files outside `site/data/` starts a run, so a change to the site goes live within minutes (since December 2026); the data commits use the workflow token, which starts no workflow. `latest.json` itself stays out of git, so the repository does not grow by half a megabyte a day. The site works out data ages itself, so they keep counting and it warns if the daily update stops, the satellite composite is more than 10 days old, or NOAA's SIR report is more than 3 days old.

## Output format (`site/data/latest.json`)

| Field | Content |
|---|---|
| `generated`, `sample` | Build time (UTC) and whether the inputs were synthetic |
| `sources` | Data time, age in days and dataset page link for each input, and whether a fallback was used |
| `settings`, `stats` | Run parameters (threshold, background block, windage, diffusion, step, days, particle cap, risk radius and levels, cell size); pixel counts, including `land` (candidates skipped because they touch land), `particle_weight` (seeds per particle, used to weight the counts), and `near`: the share of the sea within 150 km of the island that the satellite image left empty, mostly clouds (`cloud_share`), which turns on the site's cloudy-week badge at 20% or more |
| `detections` | `[lon, lat, excess, days]` per flagged pixel, where `days` is how many days before the composite's date it was seen (0 to 6), or `null` when the daily images were unavailable |
| `forecast` | For each day 0 to 7: `[lon, lat, state]` for up to 2,500 of the particles, an even subset (0 afloat, 1 beached) |
| `sites` | Per beach and day: `risk` shown (0 Low, 1 Warning, 2 Medium, 3 High), the model's `model` levels and `count`, and `source` (`sir` or `model`) |
| `context` | `usf`: the newest USF monthly outlook (`url`, `month`); `storms`: when NHC was checked, the radius, and active Atlantic storms within it (`name`, `kind`, `distance_km`, `updated`, `url`). Either is `null` when its server did not answer |
| `region.links` | From the region file: official bulletins, storm warning services, health contacts and emergency numbers per side, shown in the health and bulletin panels |
| `region.text`, `region.learn` | From the region file, per language: interface text that only applies to the region, which replaces or adds to the general text in `site/i18n.js` under the same key (side names, official gas levels, local bulletins), and paragraphs and sources added to Learn page sections |

## Citizen sightings

Two ways in, one review:

- **The form on the site**, no account needed. It posts to a small Cloudflare Worker (`worker/`), which checks a Turnstile captcha, validates the fields and opens a GitHub issue in exactly the format the issue form produces, labeled `sargassum-report`. Notes are made one line, without heading marks or @mentions, so a note cannot add fields or notify people. The form appears once `site/config.js` names the relay; until then the site links to the issue form. Either appears only at the address `site/config.js` gives in `site`, or on the developer's own computer, so a copy published elsewhere, such as a fork not set up yet, takes no sightings and sends none to this repository (since December 2026).
- **The GitHub issue form**, for people with an account.

A maintainer checks the issue and adds the label `report-approved`. The workflow validates the report, appends it to `reports.geojson`, starts the daily update so the site shows it within minutes, and closes the issue; a rejected report gets a comment with the reason. An empty date becomes the day of filing on the island (UTC offset in the region file), and dates after filing are rejected. Moderation is built in. The Worker runs on Cloudflare's free plan; approved reports, including notes, are public.

Satellites cannot see sargassum on the beach or within about 3 km of it, so a sighting counts in the beach levels (`run.with_sightings`, since 12 November 2026). On the day it was made and the two days after, a sighting picked from the beach list raises that beach's level to the amount seen: Light is Warning, Moderate Medium, Heavy High. It never lowers a level; when several count, the newest does. A sighting at another place, given by coordinates, appears on the map only. Each beach in `latest.json` carries `sighting`, per day `[amount, date]` or `null`, and the day's history file lists the beaches a sighting counted for under `sightings`.

## Known limits

- Geostrophic currents are coarse (0.2 degrees) and miss nearshore flow, tides and wind-driven surface currents, and one day of currents is used for the whole week.
- The 7-day AFAI composite shows each patch where it was seen, up to 6 days before the image date. The map draws the 4 earliest days in gray, but the drift forecast starts every patch on the image date, so it counts a moving mat several times along its track. Starting each from the day it was seen did no better in the backtest (`CALIBRATION.md`, section 5). Clouds leave gaps.
- The land mask has cells of about 220 m, so the smallest islets and channels can be missed.
- GFS wind is on a 0.5 degree grid (about 55 km), so wind effects around the island itself are missed.
- Beach levels repeat the latest SIR report for the whole week, so sargassum on its way in does not show until NOAA's next report.
- SIR and our detections both come from satellites, which see nothing on the beach and little within about 3 km of it: near Maho Beach on 7 November 2026, the satellite product left most sea pixels within 5 km without data. Only sightings show what has landed.
- The model's levels are particle counts, not tonnage, fitted against SIR over one season.
