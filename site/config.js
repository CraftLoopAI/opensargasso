// `site` is the address this copy is published at, and `repo` its GitHub "owner/repo". The site
// takes sightings only at that address, into that repository: a copy published anywhere else,
// such as a fork not set up yet, takes none, so its sightings cannot land in another project.
// To run your own copy, see docs/RUN_YOUR_OWN.md.
// `tiles` is the basemap. OpenStreetMap's public tile server allows a community site like
// this one (https://operations.osmfoundation.org/policies/tiles/); if traffic outgrows it,
// change the URL and attribution here. The dark theme's tile filter and sea color in
// style.css are tuned to OpenStreetMap's colors.
// `report` is the sighting relay (worker/README.md): its address and the Turnstile site
// key. Left empty, the site links to the GitHub issue form instead.
window.OPENSARGASSO = {
  site: "https://craftloopai.github.io/opensargasso/",
  repo: "CraftLoopAI/opensargasso",
  report: { endpoint: "https://opensargasso-report.craftloopai.workers.dev", turnstileSiteKey: "0x4AAAAAAFWocYzorRDK2VuJ" },
  tiles: {
    url: "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    maxZoom: 18
  }
};
