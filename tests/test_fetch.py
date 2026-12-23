"""Fetching: which errors are retried, a blocked host is skipped, and the server's reason is kept."""
import datetime as dt
import io
import json
import urllib.error

import pytest

from pipeline import erddap, probe, rerun

URL = "https://data.example.org/erddap/griddap/ds.csv"


def http_error(code, body=b"", headers=None):
    return urllib.error.HTTPError(URL, code, "", headers or {}, io.BytesIO(body))


def scripted(monkeypatch, *outcomes):
    """Make urlopen raise or answer from `outcomes` in turn; returns the list of calls."""
    calls = []

    class Answer(io.BytesIO):
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def fake(req, timeout):
        calls.append(timeout)
        outcome = outcomes[len(calls) - 1]
        if isinstance(outcome, BaseException):
            raise outcome
        return Answer(outcome)

    monkeypatch.setattr(erddap.urllib.request, "urlopen", fake)
    return calls


def test_403_is_a_blocked_host_with_the_reason_and_no_retry(monkeypatch):
    calls = scripted(monkeypatch, http_error(403, b"<html> Your IP address is on this ERDDAP's request blacklist </html>"))
    with pytest.raises(erddap.HostBlocked, match="data.example.org: <html> Your IP address is on this ERDDAP's request blacklist"):
        erddap.fetch_bytes(URL, sleep=lambda s: None)
    assert len(calls) == 1


def test_other_4xx_raise_at_once_and_keep_the_reason(monkeypatch):
    calls = scripted(monkeypatch, http_error(404, b"Error { code=404; message=\"Your query produced no matching results.\" }"))
    with pytest.raises(urllib.error.HTTPError) as e:
        erddap.fetch_bytes(URL, sleep=lambda s: None)
    assert e.value.code == 404 and "no matching results" in str(e.value) and len(calls) == 1


def test_timeouts_429_and_5xx_are_retried_with_growing_waits(monkeypatch):
    calls = scripted(monkeypatch, TimeoutError("timed out"), http_error(429), http_error(503), b"ok")
    waits = []
    assert erddap.fetch_bytes(URL, sleep=waits.append) == b"ok"
    assert len(calls) == 4 and calls[0] == 90
    assert [round(w / base, 2) <= 1.25 and w >= base for w, base in zip(waits, erddap.RETRY_WAITS)] == [True] * 3


def test_a_dataset_that_is_reloading_is_retried(monkeypatch):
    reloading = b'Error { code=404; message="Not Found: Currently unknown datasetID=ncep_global_lon180"; }'
    calls = scripted(monkeypatch, http_error(404, reloading), b"ok")
    assert erddap.fetch_bytes(URL, sleep=lambda s: None) == b"ok" and len(calls) == 2


def test_retry_after_is_honored_and_the_last_error_is_reported(monkeypatch):
    scripted(monkeypatch, http_error(429, headers={"Retry-After": "200"}), http_error(500, b"oops"), http_error(500, b"oops"), http_error(500, b"oops"))
    waits = []
    with pytest.raises(RuntimeError, match="HTTP 500 oops"):
        erddap.fetch_bytes(URL, sleep=waits.append)
    assert waits[0] >= 200 and len(waits) == 3


def test_retries_stop_at_the_deadline(monkeypatch):
    calls = scripted(monkeypatch, TimeoutError("timed out"), TimeoutError("timed out"))
    with pytest.raises(RuntimeError, match="timed out"):
        erddap.fetch_bytes(URL, deadline=erddap._time.monotonic() + 5, sleep=lambda s: None)   # a 20 s wait would pass it
    assert len(calls) == 1


def test_second_run_when_the_first_had_no_fresh_wind(tmp_path):
    today, nothing_new, same_image = dt.date(2026, 10, 15), lambda url: False, lambda: "2026-10-14T12:00:00Z"
    assert rerun.needed(tmp_path, today, nothing_new, same_image)[0] is True            # no run yet today
    for wind, go in (("forecast", False), ("cached", True), ("constant", True)):
        (tmp_path / "2026-10-15.json").write_text(json.dumps({"date": "2026-10-15", "wind": wind, "afai_time": "2026-10-14T12:00:00Z", "sir_date": "2026-10-14"}))
        assert rerun.needed(tmp_path, today, nothing_new, same_image)[0] is go, wind
    (tmp_path / "2026-10-15.json").write_text("{not json")
    assert rerun.needed(tmp_path, today, nothing_new, same_image)[0] is True


def down(*args):
    raise OSError("timed out")


def test_second_run_when_noaa_posted_a_newer_sir_report(tmp_path):
    today, asked, image = dt.date(2026, 10, 15), [], lambda: "2026-10-14T12:00:00Z"
    history = lambda sir_date: (tmp_path / "2026-10-15.json").write_text(json.dumps({"wind": "forecast", "afai_time": "2026-10-14T12:00:00Z", "sir_date": sir_date}))  # noqa: E731
    posted = lambda *days: lambda url: asked.append(url[-13:-4]) or url[-12:-4] in days  # noqa: E731

    history("2026-10-13")
    go, why = rerun.needed(tmp_path, today, posted("20261014"), image)
    assert go is True and "2026-10-14" in why
    assert asked == ["_20261014"]                         # yesterday's at most: a day's report comes out the next day
    assert rerun.needed(tmp_path, today, posted(), image)[0] is False
    assert rerun.needed(tmp_path, today, down, image)[0] is False   # no answer: a second run would get no more

    asked.clear()
    history("2026-10-14")
    assert rerun.needed(tmp_path, today, posted("20261014"), image)[0] is False and asked == []   # it already has the newest

    history(None)                                         # the first run got no SIR report at all
    assert rerun.needed(tmp_path, today, posted("20261011"), image)[0] is True


def test_second_run_when_a_newer_satellite_image_is_out(tmp_path):
    today, nothing_new = dt.date(2026, 10, 15), lambda url: False
    (tmp_path / "2026-10-15.json").write_text(json.dumps({"wind": "forecast", "afai_time": "2026-10-13T12:00:00Z", "sir_date": "2026-10-13"}))
    go, why = rerun.needed(tmp_path, today, nothing_new, lambda: "2026-10-14T12:00:00Z")   # the first ran before the night's image
    assert go is True and "satellite image of 2026-10-14" in why
    assert rerun.needed(tmp_path, today, nothing_new, lambda: "2026-10-13T12:00:00Z")[0] is False
    go, why = rerun.needed(tmp_path, today, nothing_new, down)
    assert go is False and "ERDDAP" in why
    assert rerun.needed(tmp_path, today, lambda url: url.endswith("_20261014.kmz"), down)[0] is True   # one server is enough


def test_newest_satellite_image_is_read_from_erddaps_time_axis():
    asked = []

    def answer(url, timeout, waits):
        asked.append(url)
        return "time\nUTC\n2026-10-19T12:00:00Z\n"
    assert rerun.latest_image(answer) == "2026-10-19T12:00:00Z"
    assert asked[0].endswith("/griddap/noaa_aoml_atlantic_oceanwatch_AFAI_7D.csv?time%5Blast%5D")
    with pytest.raises(ValueError):
        rerun.latest_image(lambda url, timeout, waits: "<html>maintenance</html>")


def test_probe_reports_answers_refusals_and_silence():
    class Answer(io.BytesIO):
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    assert probe.check(URL, opener=lambda req, timeout: Answer(b"time,latitude\n UTC"))[::2] == (200, "time,latitude UTC")

    def refuse(req, timeout):
        raise http_error(403, b"blacklist")

    def silent(req, timeout):
        raise urllib.error.URLError(TimeoutError("timed out"))

    assert probe.check(URL, opener=refuse)[::2] == (403, "blacklist")
    assert probe.check(URL, opener=silent)[0] == "no answer"
    labels = [label for label, _ in probe.candidates()]
    assert labels[0].startswith("wind: UCAR") and any("NHC" in label for label in labels)


def test_probe_asks_about_the_region_this_copy_publishes(monkeypatch):
    from pipeline import run
    monkeypatch.setattr(run, "DEFAULT_REGION", "sxm")
    lat, lon = probe.region_point()
    assert (lat, lon) == tuple(round(x, 2) for x in run.load_region("sxm")["view"]["center"])
    urls = dict(probe.candidates())
    assert f"latitude={lat}&longitude={lon}" in urls["wind: Open-Meteo GFS"]
    assert f"({round(lon - probe.HALF_DEG, 2)}):1:({round(lon + probe.HALF_DEG, 2)})" in urls["wind: PacIOOS ERDDAP (second)"]
