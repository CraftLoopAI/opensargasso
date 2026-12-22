# Run your own copy

OpenSargasso is meant to be copied. A government, a university or a community group can run the same site for its own coast: a daily update from NOAA's open satellite data, a level for each beach, and sightings from residents, all on GitHub's free services. This guide sets up a copy for one island.

You need:

- **A GitHub account.** For a government or an organization, use an organization account, so the site does not depend on one person.
- **Python 3.11 or newer** on your computer, to build the land mask and try the site before it goes online. See the [README](../README.md#quick-start).
- **Your beaches**, each with the OpenStreetMap feature its position comes from.

## 1. Copy the repository

Fork the repository on GitHub, or create a new repository and push a copy to it. A fork starts with two things turned off that the site needs:

- **Actions:** open the Actions tab and enable the workflows.
- **Issues:** in Settings, General, Features, turn on Issues. Sightings arrive as issues.

Then, in your copy:

- Delete the files in `site/data/history/`. They are Saint Martin's daily history; the daily update starts your own.
- Replace `site/data/reports.geojson` with `{"type": "FeatureCollection", "features": []}`, so Saint Martin's sightings do not appear on your map.
- Keep `regions/sxm.json` and `regions/land/sxm.json`. The tests use them to check the code.

## 2. Describe your island

Copy `regions/sxm.json` to `regions/<id>.json`, where `<id>` is a short lowercase name for your region, and change these fields:

| Field | What to put |
|---|---|
| `id`, `name` | The short name and the name shown on the site |
| `bbox` | The area the satellite data is read for, in degrees. Leave room for a week of drift: Saint Martin's box reaches 2.4 to 4.6 degrees (about 270 to 480 km) from the island. A larger box means larger daily downloads |
| `view` | The map's center, `[latitude, longitude]`, and zoom |
| `utc_offset_hours` | The island's offset from UTC, used to date sightings sent without a date |
| `land_mask` | `land/<id>.json`, built in step 3 |
| `links` | Official bulletins, weather warning services, health contacts and emergency numbers, see below |
| `sites` | One entry per beach: `id`, `name`, `side`, `lat`, `lon`, and `osm`, the OpenStreetMap features its position comes from, such as `w151155089` for a way |

`side` groups the beaches on the site. `FR` and `NL` show as "French side" and "Dutch side"; any other value shows as written, such as `North coast`. Leave it out of every beach to show one list.

In `links`:

- `bulletins` have an `id` and a `url`. The site shows the name given for that `id` under `bName` in `site/i18n.js`, or the `id` itself: add a name in every language for a new one.
- `warnings` and `health` have a `name`, a `url` and, optionally, a `side`.
- `emergency` lists the numbers for each `side`, with what each is for: `medical`, `all`, `ambulance` or `police`.

Leave `afai`, `drift`, `risk` and `storm_radius_km` as they are to start. They were set for Saint Martin. `risk` holds the drift model's thresholds, which only apply to a beach that NOAA's report gives no level (step 4 and [CALIBRATION.md](CALIBRATION.md)). `drift.wind_ms` and `drift.fallback_current_ms` are the trade wind and current used only when no forecast can be downloaded.

The site offers every language in `site/i18n.js`. The region's `languages` field does not change that.

## 3. Build the land mask

```bash
python -m pipeline.landmask --region <id>
```

This downloads the OpenStreetMap coastline for your box, plus 1.5 degrees around it, and writes `regions/land/<id>.json`. You run it once; the daily update only reads the file. If the Overpass server is busy, name another with `--overpass`. The mask is OpenStreetMap data under the ODbL: keep its credit.

## 4. Point the workflows and the issue form at your region

- In `.github/workflows/daily.yml`, replace `sxm` with your id in three places: `--region sxm` in the build step, and `wind-sxm-` in the cache's `key` and `restore-keys`.
- In `.github/workflows/report.yml`, replace `--region sxm`, which checks each sighting against your beaches.
- In `.github/ISSUE_TEMPLATE/sargassum-report.yml`, list your beaches under Beach, spelled exactly as in your region file, with Other last. A sighting whose beach name differs by one character is rejected.
- In `tests/test_sites.py`, change `load_region("sxm")` to your id. That test checks the issue form against the region file, and the daily update runs the tests first, so it stops until the two match.

`tests.yml` can keep `sxm`: its sample run only tests the code.

## 5. Try it on your computer

```bash
python -m pytest
python -m pipeline.run --region <id> --no-history
python -m pipeline.serve --open
```

Then check the beach levels. Each beach takes the level of the nearest coastal segment in NOAA's Sargassum Inundation Risk (SIR), if one lies within 3 km. A beach with none that close gets the drift model's level instead: in `site/data/latest.json`, its `source` is `model` rather than `sir`. If many of your beaches show `model`, check on [NOAA's SIR page](https://cwcgom.aoml.noaa.gov/SIR/) whether SIR covers your coast.

## 6. Site settings

In `site/config.js`:

- **`site`:** the address your copy is published at, such as `https://<owner>.github.io/<repository>/`. The site takes sightings only at this address, and on your own computer. Until you set it, your copy shows a note instead of the sighting form, so no sighting goes to another project.
- **`repo`:** your `owner/repository`. The GitHub button opens the sighting issue form there.
- **`report`:** the sighting relay. The one already there belongs to the original project and accepts only its site. Leave `endpoint` and `turnstileSiteKey` empty to use the GitHub issue form, which needs a GitHub account to report. To take sightings without an account, deploy your own relay ([worker/README.md](../worker/README.md)), put its address and Turnstile site key here, and set `REPO` and `ALLOWED_ORIGINS` in `worker/wrangler.toml`. A test checks that the relay's settings accept your `site`.
- **`tiles`:** the basemap. The OpenStreetMap tile server's usage policy applies.

Run `python -m pytest` again afterwards.

## 7. Text that still names Saint Martin

Some text is still part of the site's code rather than the region file. Change it in every language block:

- `site/index.html`: the page title and the description.
- `site/i18n.js`: `title`; the side names in `side`; `bName`, the bulletin names; and the health panel. `healthBands` and `healthSource` give France's hydrogen sulfide levels, which apply on the French side of Saint Martin. Replace them with what your health authority publishes.
- `site/learn.js`: the section on the season gives 2025 figures for Saint-Martin and Saint-Barthélemy.

## 8. Put it online

1. In Settings, Pages, set Source to GitHub Actions.
2. In Issues, Labels, create `sargassum-report` and `report-approved` if your copy does not have them.
3. Decide who approves sightings. Anyone with write access who adds `report-approved` to a sighting publishes it, note included.
4. In Actions, run Daily update by hand. After that it runs every day at 07:23 UTC, and again at 16:53 UTC when NOAA has posted something new. GitHub often starts it hours late. A push that changes the site's files, outside `site/data/`, also starts it, so a change to the site goes live within minutes.
5. Open the site. Check the place name, the beaches and the data dates, send a test sighting, and close its issue without approving it.

## Credits and licenses

Keep `LICENSE`: the code is MIT, and its notice stays with every copy. The land mask is OpenStreetMap data under the ODbL, and the satellite and ocean data stay under their providers' terms ([DATA_SOURCES.md](DATA_SOURCES.md)). The site's Data and methods view credits each source.
