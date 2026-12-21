"""site/config.js names where this copy is published, and its sighting form posts to a relay that accepts that address."""
import pathlib
import re
import tomllib
import urllib.parse

ROOT = pathlib.Path(__file__).resolve().parent.parent
CONFIG = (ROOT / "site" / "config.js").read_text(encoding="utf-8")
RELAY = tomllib.loads((ROOT / "worker" / "wrangler.toml").read_text(encoding="utf-8"))["vars"]


def setting(name: str) -> str:
    m = re.search(rf'\b{name}: "([^"]*)"', CONFIG)
    return m.group(1) if m else ""


def test_the_site_address_and_repository_are_set():
    site = urllib.parse.urlsplit(setting("site"))
    assert site.scheme == "https" and site.netloc, "set `site` in site/config.js to the address this copy is published at"
    assert re.fullmatch(r"[\w.-]+/[\w.-]+", setting("repo")), "set `repo` in site/config.js to this copy's GitHub owner/repo"


def test_the_form_posts_to_a_relay_that_accepts_this_site():
    if not setting("endpoint"):
        return  # no relay: the site links to the GitHub issue form
    site = urllib.parse.urlsplit(setting("site"))
    origins = [o.strip().lower() for o in RELAY["ALLOWED_ORIGINS"].split(",")]
    assert f"{site.scheme}://{site.netloc}".lower() in origins, (
        "the relay in site/config.js does not accept this site: deploy your own (worker/README.md) and list the site in "
        "worker/wrangler.toml, or leave report.endpoint empty to use the GitHub issue form")
    assert RELAY["REPO"].lower() == setting("repo").lower(), "worker/wrangler.toml opens issues in another repository than site/config.js names"
