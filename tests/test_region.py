"""The region this copy publishes, and the text that only applies there.

regions/default.txt names the region for the commands, the workflows and the tests. A region
file's `text` replaces or adds interface text per language (side names, official gas levels,
local bulletins), and its `learn` adds local paragraphs and sources to Learn page sections.
"""
import json
import pathlib
import re

from pipeline import run

ROOT = pathlib.Path(__file__).resolve().parent.parent
REGIONS = sorted(p for p in (ROOT / "regions").glob("*.json"))
SITE_LANGS = set(re.findall(r"^  (\w\w): \{", (ROOT / "site" / "i18n.js").read_text(encoding="utf-8"), re.M))


def learn_sections():
    text = (ROOT / "site" / "learn.js").read_text(encoding="utf-8")
    return {s["id"] for s in json.loads(text[text.index("{"):text.rindex("}") + 1])["en"]["sections"]}


def test_the_default_region_is_one_line_naming_a_region_file():
    lines = (ROOT / "regions" / "default.txt").read_text(encoding="utf-8").splitlines()
    assert lines == [run.DEFAULT_REGION]
    assert run.load_region(run.DEFAULT_REGION)["id"] == run.DEFAULT_REGION


def test_region_text_has_the_same_keys_in_every_site_language():
    assert SITE_LANGS == {"en", "fr", "nl"}
    for path in REGIONS:
        text = json.loads(path.read_text(encoding="utf-8")).get("text")
        if not text:
            continue
        assert set(text) == SITE_LANGS, path.name
        en = text["en"]
        for lang, block in text.items():
            assert set(block) == set(en), (path.name, lang)
            for key, value in block.items():
                assert type(value) is type(en[key]), (path.name, lang, key)
                if isinstance(value, (list, dict)):
                    assert len(value) == len(en[key]), (path.name, lang, key)
            assert "\\u2014" not in json.dumps(block), (path.name, lang)   # house style: no em dashes (escaped by json.dumps)


def test_region_learn_adds_to_existing_sections_with_sources():
    sections = learn_sections()
    for path in REGIONS:
        learn = json.loads(path.read_text(encoding="utf-8")).get("learn")
        if not learn:
            continue
        assert set(learn) == SITE_LANGS, path.name
        for lang, extra in learn.items():
            assert set(extra) == set(learn["en"]) and set(extra) <= sections, (path.name, lang)
            for sid, more in extra.items():
                assert more["text"] and all(p.strip() for p in more["text"]), (path.name, lang, sid)
                assert all(url.startswith("https://") and label for label, url in more["sources"]), (path.name, lang, sid)
                assert [u for _, u in more["sources"]] == [u for _, u in learn["en"][sid]["sources"]], (path.name, lang, sid)


def test_the_island_is_not_named_in_the_site_code():
    region = run.load_region(run.DEFAULT_REGION)
    code = (ROOT / "site" / "i18n.js").read_text(encoding="utf-8")
    assert region["name"] not in code
    for lang in region.get("text", {}).values():
        for name in lang.get("side", {}).values():
            assert name not in code, name


def test_the_site_gets_the_region_text(tmp_path):
    assert run.main(["--sample", "--no-history", "--out", str(tmp_path)]) == 0
    region = json.loads((tmp_path / "latest.json").read_text())["region"]
    source = run.load_region(run.DEFAULT_REGION)
    assert region["id"] == run.DEFAULT_REGION
    assert region.get("text") == source.get("text") and region.get("learn") == source.get("learn")
