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
| `text` | Text that only applies to your island, in every language, see below |
| `learn` | Local paragraphs and sources for the Learn page, see below |
| `sites` | One entry per beach: `id`, `name`, `side`, `lat`, `lon`, and `osm`, the OpenStreetMap features its position comes from, such as `w151155089` for a way |

`side` groups the beaches on the site. Name each group under `side` in `text`, in every language: Saint Martin's `FR` is "French side". A group without a name shows its code. Leave `side` out of every beach to show one list.

In `links`:

- `bulletins` have an `id` and a `url`. The site shows the name and description given for that `id` under `bName` and `bDesc`: in `site/i18n.js` for NOAA's, USF's and CERMES's outlooks, which cover the whole Caribbean, and in your region's `text` for a local one. Without a name it shows the `id`.
- `warnings` and `health` have a `name`, a `url` and, optionally, a `side`.
- `emergency` lists the numbers for each `side`, with what each is for: `medical`, `all`, `ambulance` or `police`.

Leave `afai`, `drift`, `risk` and `storm_radius_km` as they are to start. They were set for Saint Martin. `risk` holds the drift model's thresholds, which only apply to a beach that NOAA's report gives no level (step 5 and [CALIBRATION.md](CALIBRATION.md)). `drift.wind_ms` and `drift.fallback_current_ms` are the trade wind and current used only when no forecast can be downloaded.

The site offers every language in `site/i18n.js`. The region's `languages` field does not change that.

### Text that only applies to your island

`text` holds, for each language the site offers, the interface text that only applies to your region. Under the same key, it replaces or adds to the general text in `site/i18n.js`. Saint Martin's has:

- `side`: the names of the beach groups.
- `healthIntro`, `healthBands` and `healthSource`: the official hydrogen sulfide levels that apply on the French side, and where they come from. Without `healthBands`, the health panel gives the general advice without a table of levels. Only add levels your health authority publishes.
- `bName` and `bDesc`: Météo-France's local bulletin.
- `warningsHelp`, `mSides` and `colSide`: wording for an island with two sides.

Any other key in `site/i18n.js` can be replaced the same way. Give every language the same keys; a test checks it.

`learn` adds paragraphs and sources to a section of the Learn page, by the section's `id` in `site/learn.js`. Saint Martin's adds its 2025 stranding season to `season`.

## 3. Build the land mask

```bash
python -m pipeline.landmask --region <id>
```

This downloads the OpenStreetMap coastline for your box, plus 1.5 degrees around it, and writes `regions/land/<id>.json`. You run it once; the daily update only reads the file. If the Overpass server is busy, name another with `--overpass`. The mask is OpenStreetMap data under the ODbL: keep its credit.

## 4. Name your region and list your beaches

- Put your region's id in `regions/default.txt`. The daily update, the sighting workflow, the commands and the tests all use the region named there.
- In `.github/ISSUE_TEMPLATE/sargassum-report.yml`, list your beaches under Beach, spelled exactly as in your region file, with Other last. A sighting whose beach name differs by one character is rejected. A test checks that the two lists match, and the daily update runs the tests first, so it stops until they do.

## 5. Try it on your computer

```bash
python -m pytest
python -m pipeline.run --no-history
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

## 7. The page title

`site/index.html` holds the page's title and description. They stay in the HTML because link previews, such as WhatsApp's, read them without running the site's code. Change both to name your island. Everything else that names Saint Martin is in `regions/sxm.json`, which your copy no longer publishes once `regions/default.txt` names your region.

## 8. Put it online

1. In Settings, Pages, set Source to GitHub Actions.
2. In Issues, Labels, create `sargassum-report` and `report-approved` if your copy does not have them.
3. Decide who approves sightings. Anyone with write access who adds `report-approved` to a sighting publishes it, note included.
4. In Actions, run Daily update by hand. After that it starts every two hours and goes ahead when NOAA has posted something new. GitHub often starts it hours late or skips it; the sighting relay's Worker, if you deploy it, also starts it every two hours on a timer ([worker/README.md](../worker/README.md#the-timer)). A push that changes the site's files, outside `site/data/`, also starts it, so a change to the site goes live within minutes.
5. Open the site. Check the place name, the beaches and the data dates, send a test sighting, and close its issue without approving it.

## Credits and licenses

Keep `LICENSE`: the code is MIT, and its notice stays with every copy. The land mask is OpenStreetMap data under the ODbL, and the satellite and ocean data stay under their providers' terms ([DATA_SOURCES.md](DATA_SOURCES.md)). The site's Data and methods view credits each source.
