"""v0.61: two desks that the runs already write for, and showed old snapshots.

1. Bonds. The daily file had the day's curve and fund prices collected by hand in October, so the desk could not use
   it: it would have repriced a fund from an old price on a new curve. The run now takes each fund's newest close, and
   the desk takes the file only when every priced fund's close is within a week of the curve.
2. Futures. The weekly run on GitHub writes the Databento record. The desk was built to show it beside the long record
   and never received it, so a public page said "Pending: needs your DATABENTO_API_KEY".
3. A desk that is part published file and part snapshot says which part is which.
4. A desk opened by its own link is folded the same way as one reached from another desk.
"""
from __future__ import annotations

import copy
import functools
import http.server
import json
import shutil
import subprocess
import sys
import threading
from pathlib import Path

import pandas as pd
import pytest

from buildout import bondlab

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "site" / "src"


# ---------------------------------------------------------------- 1. the run takes the day's fund closes
def _facts():
    return {"TLT": {"price": 81.34, "as_of": "2026-10-23", "price_src": "tp-tlt-close", "duration": 14.85},
            "IEF": {"price": 91.05, "as_of": "2026-10-23", "price_src": "tp-ief-close", "duration": 6.83},
            "SHY": {"price": 81.28, "as_of": "2026-10-21", "price_src": "bd-shy-nav", "duration": 1.79},
            "EDV": {"price": 57.71, "as_of": "2026-10-21", "price_src": "bd-edv-nav", "duration": 23.9},
            "ZROZ": {"price": None, "as_of": None}}


def test_the_days_closes_replace_the_reported_prices_and_a_failure_keeps_the_old_one():
    facts = _facts()
    asked = []

    def fetch(t):
        asked.append(t)
        if t == "EDV":
            return pd.Series(dtype=float), "none", {"yahoo": "HTTP 429", "stooq": "empty"}
        if t == "SHY":                                                            # a tenth of the fund's price: another instrument's quote
            return pd.Series([8.1], index=pd.to_datetime(["2026-12-24"])), "yahoo", {}
        if t == "IEF":
            raise RuntimeError("socket closed")
        return pd.Series([82.10, 82.55], index=pd.to_datetime(["2026-12-23", "2026-12-24"])), "stooq", {}

    r = bondlab.live_prices(facts, fetch)
    assert asked == ["TLT", "IEF", "SHY", "EDV"], "a fund with no reported price is not asked for"
    assert r["asked"] == 4 and r["answered"] == 1 and r["sources"] == {"stooq": 1} and r["as_of"] == "2026-12-24"
    assert facts["TLT"] == {"price": 82.55, "as_of": "2026-12-24", "price_src": "stooq close", "duration": 14.85}
    assert facts["SHY"]["price"] == 81.28 and facts["SHY"]["as_of"] == "2026-10-21" and "implausible close" in r["failed"]["SHY"]
    assert facts["EDV"]["price_src"] == "bd-edv-nav" and "HTTP 429" in r["failed"]["EDV"] and "socket closed" in r["failed"]["IEF"]


def test_the_treasurys_date_is_written_as_an_iso_date():
    assert bondlab.iso_date("12/24/2026") == "2026-12-24" and bondlab.iso_date("1/5/2027") == "2027-01-05"
    assert bondlab.iso_date("2026-10-23") == "2026-10-23" and bondlab.iso_date("soon") is None and bondlab.iso_date(None) is None
    cli = (ROOT / "buildout" / "cli.py").read_text()
    assert 'bondlab.iso_date(d.get("date")) or d.get("date")' in cli and 'meta["fund_prices"] = bondlab.live_prices(facts)' in cli


# ---------------------------------------------------------------- 2 to 4. what the desks show
@pytest.fixture(scope="module")
def built(tmp_path_factory):
    pytest.importorskip("playwright.sync_api")
    out = tmp_path_factory.mktemp("v61") / "site"
    subprocess.run([sys.executable, str(ROOT / "scripts" / "build_site.py"), str(ROOT / "site"), str(out)], check=True, capture_output=True, timeout=300)

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a, **k):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(out)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()
    shutil.rmtree(out, ignore_errors=True)


def _bonds(current: bool) -> dict:
    """The published bonds file with its curve dated Dec 24 and its fund prices either of that day or two months old."""
    b = json.loads((ROOT / "site" / "data" / "bonds.json").read_text())
    b["curve_meta"] = {"as_of": "2026-12-24", "source": "US Treasury (live)"}
    for f in b["funds"].values():
        if f.get("price") is not None:
            f["price_as_of"] = "2026-12-24" if current else "2026-10-21"
    b["funds"]["TLT"]["price"] = 83.21
    return b


READ = """(v) => { const el = document.querySelector('#view-' + v), b = el.querySelector('.snap-badge');
  return { badge: b ? b.innerText : null, lede: (document.querySelector('#bd-lede') || {}).innerText || '', len: el.innerText.length,
    tile: [...el.querySelectorAll('#ft-tiles > *')].map((x) => x.innerText.replace(/\\n/g, ' | '))[3] || '', status: (document.querySelector('#ft-status-p') || {}).innerText || '',
    rows: document.querySelectorAll('#ft-live tbody tr').length, bad: /NaN|undefined|\\[object/.test(el.innerText) }; }"""


def _open(browser, base, view, files=None, deep=True):
    pg = browser.new_page(viewport={"width": 1280, "height": 900})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    for name, body in (files or {}).items():
        pg.route(f"**/data/{name}", lambda route, request, body=body: route.fulfill(status=200, content_type="application/json", body=json.dumps(body)))
    if deep:
        pg.goto(f"{base}/library.html#{view}")
        pg.wait_for_timeout(8500)
    else:
        pg.goto(f"{base}/library.html")
        pg.wait_for_timeout(8000)
        pg.evaluate("(v) => { location.hash = v; }", view)
        pg.wait_for_timeout(2500)
    got = pg.evaluate(READ, view)
    pg.close()
    assert errs == [] and not got["bad"], (view, errs)
    return got


def test_the_bonds_desk_takes_the_file_only_when_its_fund_prices_are_the_curves_day(built):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        cur = _open(b, built, "bonds", {"bonds.json": _bonds(True)})
        nav = _open(b, built, "bonds", {"bonds.json": _bonds(True)}, deep=False)
        old = _open(b, built, "bonds", {"bonds.json": _bonds(False)})
        one = _bonds(True)
        one["funds"]["EDV"]["price_as_of"] = "2026-10-21"                          # one fund no source answered for
        mixed = _open(b, built, "bonds", {"bonds.json": one})
        b.close()
    assert cur["badge"].startswith("Curve and fund prices of Dec 24, 2026 · fund durations as their sponsors reported them, "), cur["badge"]
    assert "from $83.21" in cur["lede"] and "(Dec 24, 2026)" in cur["lede"] and cur["badge"] == nav["badge"] and cur["len"] == nav["len"]
    for stale in (old, mixed):                                                     # an old price on a new curve is never shown
        assert stale["badge"].startswith("Snapshot of ") and "not refreshed daily" in stale["badge"], stale["badge"]
        assert "$83.21" not in stale["lede"]


def test_the_futures_desk_shows_the_weekly_databento_record(built):
    from playwright.sync_api import sync_playwright
    real = json.loads((ROOT / "site" / "data" / "futures.json").read_text())
    bent = copy.deepcopy(real)
    bent.pop("book")
    with sync_playwright() as p:
        b = p.chromium.launch()
        live = _open(b, built, "futures")
        nav = _open(b, built, "futures", deep=False)
        broken = _open(b, built, "futures", {"futures.json": bent})
        b.close()
    day = real["built"][:10]
    assert live["tile"].startswith("Live | Databento run") and day in live["tile"] and live["rows"] == len(real["tests"]), live["tile"]
    assert "needs your DATABENTO_API_KEY" not in live["tile"] and "needs your key" not in live["status"] and f"last run {day}" in live["status"]
    assert live["badge"].startswith("Long record: snapshot of ") and "Databento record: run of " in live["badge"] and live["badge"].endswith("refreshed weekly")
    assert live["len"] == nav["len"] and live["badge"] == nav["badge"], "a desk opened by its own link is folded like one reached from another"
    assert broken["tile"].startswith("Pending") and broken["badge"].startswith("Snapshot of "), "a file the desk cannot read leaves the long record alone"


def test_the_wiring_is_in_the_library_and_not_the_summary():
    boot = (SRC / "boot.js").read_text()
    assert '"reality", "bonds", "futures"];' in boot and "SNAP29.futures.runs.databento = fu" in boot
    assert "delete root.dataset.folded" in boot and "futures.json is not in the shape its desk reads; the desk shows the long record only" in boot
    assert "if (current) takeDaily(\"bonds\"" in boot, "a bonds file with old fund prices is skipped without being reported as a fault"
    core = (ROOT / "site" / "core.html").read_text()
    assert "SNAP_NOTE" not in core or "Curve and fund prices of" not in core       # badges.js is a library module


# ---------------------------------------------------------------- the notes
def test_the_release_is_written_down():
    import buildout
    assert buildout.__version__ == "0.61.0"
    assert '["v0.61", "Dec 25, 2026"' in (SRC / "reference.js").read_text() and "Version 0.61:" in (ROOT / "CHANGELOG.md").read_text()
    assert "- v0.61:" in (ROOT / "docs" / "REFERENCE.md").read_text()
    files = len(list((ROOT / "tests").glob("test_*.py")))
    assert f"const TEST_FILES = {files};" in (SRC / "landing.js").read_text() and f"in {files} files on every push" in (ROOT / "README.md").read_text()
