"""v0.58: a run that was failing with nothing wrong, and four desks that were not showing what they said.

1. Every daily run from Dec 15 to Dec 22 was marked failed by one status check, "Every file was rewritten by this
   run". The check reads the checkout's time from files no step writes; README.md was on that list, and since v0.55
   the memo step rewrites it. Nothing was stale. The list now holds only files the run never writes, and a test reads
   the workflow to keep it so.
2. A page opened straight on a desk that reads a daily file (a deep link, a reload) drew the built-in snapshot, and
   when the file arrived the "Snapshot of" label came off while the old figures stayed. The wait for the file is now
   installed before the first view is drawn.
3. Technicals and Statements read their daily files: every holding, not oil, gas and the VIX from October.
4. The daily Reality check gets the two inputs it was not passed, so its file carries what its desk reads.
"""
from __future__ import annotations

import functools
import http.server
import json
import os
import re
import shutil
import subprocess
import sys
import threading
from datetime import datetime, timezone
from pathlib import Path

import pytest
import yaml

from buildout import status

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "site" / "src"
DATA = ROOT / "site" / "data"


# ---------------------------------------------------------------- 1. the status check that failed every run
def _written_by_the_run() -> set[str]:
    """Every repository path the daily workflow's commit step adds, and every file a script it runs writes by default."""
    wf = yaml.safe_load((ROOT / ".github" / "workflows" / "daily.yml").read_text())
    runs = "\n".join(s.get("run", "") for j in wf["jobs"].values() for s in j.get("steps", []))
    added = set()
    for line in runs.splitlines():
        m = re.search(r"\bgit add (.+?)(?:;|#|$)", line)
        if m:
            added.update(x for x in m.group(1).split() if not x.startswith("-"))
    return added


def test_the_checkout_time_is_read_only_from_files_the_run_never_writes():
    added = _written_by_the_run()
    assert {"README.md", "docs/MEMO.md", "site/data", "site/tearsheet.pdf"} <= added      # the workflow is being read
    for ref in status.CHECKOUT_REFS:
        assert (ROOT / ref).exists(), ref
        assert not any(ref == a or ref.startswith(a.rstrip("/") + "/") for a in added), f"{ref} is written by the daily run"
    assert "README.md" not in status.CHECKOUT_REFS and "docs/MEMO.md" not in status.CHECKOUT_REFS
    memo = (ROOT / "scripts" / "memo.py").read_text()
    assert 'ROOT / "README.md"' in memo                                   # the step that made README.md a wrong reference
    assert not any(Path(r).name in memo for r in status.CHECKOUT_REFS)


def _status_with_times(tmp_path, monkeypatch, ref_time, file_time, readme_time):
    out = tmp_path / "out"
    out.mkdir(exist_ok=True)
    for name in ("macro.json", "report.json"):
        (out / name).write_text(json.dumps({"schema": 1}))
        os.utime(out / name, (file_time, file_time))
    ref, readme = tmp_path / "ref.toml", tmp_path / "README.md"
    ref.write_text("x")
    readme.write_text("x")
    os.utime(ref, (ref_time, ref_time))
    os.utime(readme, (readme_time, readme_time))
    monkeypatch.setattr(status, "CHECKOUT_REFS", (str(ref),))
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    st = status.build_status(out, now=datetime(2026, 12, 22, 4, 30, tzinfo=timezone.utc))
    return {c["name"]: c for c in st["checks"]}.get("Every file was rewritten by this run")


def test_a_readme_rewritten_late_in_the_run_no_longer_fails_it(tmp_path, monkeypatch):
    t0 = datetime(2026, 12, 22, 3, 50, tzinfo=timezone.utc).timestamp()
    # the run: checkout at t0, files written minutes later, README rewritten by the memo step after all of them
    c = _status_with_times(tmp_path, monkeypatch, ref_time=t0, file_time=t0 + 600, readme_time=t0 + 1800)
    assert c is not None and c["ok"] and c["detail"] == ""
    # and the check still does its job: a file the run did not rewrite carries the checkout's time
    c = _status_with_times(tmp_path, monkeypatch, ref_time=t0, file_time=t0, readme_time=t0 + 1800)
    assert c is not None and not c["ok"] and "macro.json" in c["detail"] and "kept from an earlier run" in c["detail"]


def test_the_published_status_shows_what_went_wrong():
    """The committed status.json is from a run under the old list: it is the evidence, until the next run replaces it."""
    st = json.loads((DATA / "status.json").read_text())
    c = {x["name"]: x for x in st["checks"]}.get("Every file was rewritten by this run")
    if c is None or c["ok"]:
        pytest.skip("the daily run has published a status under the corrected list")
    listed = {n.strip() for n in c["detail"].replace(" kept from an earlier run", "").split(",")}
    assert listed == set(st["files"])                                      # every tracked file at once: not staleness, a wrong clock
    days = {v["written_utc"][:10] for v in st["files"].values() if v.get("written_utc")}
    assert days == {st["generated_utc"][:10]}                              # and all of them written on the run's own day


# ---------------------------------------------------------------- 2. the reality check's two inputs
def test_the_daily_reality_check_is_passed_the_runs_own_research_and_brain(tmp_path):
    from buildout import cli
    assert cli.reality_inputs(tmp_path) == (None, None)
    latest, series = cli.reality_inputs(DATA)
    R = json.loads((DATA / "research.json").read_text())["hedge"]["latest"]
    assert latest == {"month": R["month"], "corr": R["corr"], "infl_avg": R["infl_avg"]} and -1 <= latest["corr"] <= 1
    assert series["cols"].index("eq") >= 0 and len(series["z"]) == len(series["cols"])
    from buildout import assumptions
    cc = assumptions.crisis_correlation(series)
    assert set(cc) == set(series["cols"]) - {"eq"} and all(-1 <= v["all"] <= 1 for v in cc.values())
    # a file that is not in shape gives nothing, and the block is left out rather than guessed
    (tmp_path / "research.json").write_text(json.dumps({"hedge": {"latest": {"month": "2026-12", "corr": 7.0}}}))
    (tmp_path / "brain.json").write_text(json.dumps({"series": {"cols": ["eq", "oil"], "z": [[0.1]]}}))
    assert cli.reality_inputs(tmp_path) == (None, None)
    (tmp_path / "research.json").write_text("{not json")
    assert cli.reality_inputs(tmp_path)[0] is None
    src = (ROOT / "buildout" / "cli.py").read_text()
    assert "latest, series = reality_inputs(a.out)" in src and "o = assumptions.build(dl, L, mlo, latest, series)" in src
    assert "assumptions.build(dl, L, mlo, None, None)" not in src


# ---------------------------------------------------------------- 3. the page's own code
def test_the_wait_for_the_daily_files_is_installed_before_anything_is_drawn():
    boot = (SRC / "boot.js").read_text()
    wait, first = boot.index("DAILY.ready = new Promise("), boot.index("show(location.hash.slice(1), false);")
    assert wait < first and boot.count("show(location.hash.slice(1), false);") == 1
    assert 'const DAILY_VIEWS = ["labs", "ml", "portfolio", "geometry", "analysis", "reality", "bonds", "futures"];' in boot      # v0.61 added the last two
    assert boot.index("const DAILY_VIEWS") < first
    assert "if (current === \"analysis\") RENDER.analysis();" in boot      # the later redraw goes through the wait too
    assert 'guard("Technicals and fundamentals", renderAnalysisDesk, $("#an-tiles"));\n    } else if (cn)' not in boot
    assert 'const files = ["labs", "ml", "rl", "portfolio", "geometry", "technicals", "statements", "reality", "bonds", "futures"];' in boot
    badges = (SRC / "badges.js").read_text()
    assert "analysis: () => (LIVE.technicals && LIVE.statements ? null : SNAP16.technicals.as_of)," in badges
    assert "reality: () => (LIVE.reality ? null : SNAP15.reality.checks.correlation.now.month)," in badges
    assert "bonds: () => (LIVE.bonds ? null : SNAP17.bonds.curve_meta.as_of)," in badges      # v0.61: Bonds keeps its label until its fund prices are the curve's day


def test_the_bonds_desk_no_longer_calls_october_22_today():
    body, bonds = (SRC / "body.html").read_text(), (SRC / "bonds.js").read_text()
    assert "One day's tape · October 22, 2026, intraday" in body and "Today's tape" not in body
    assert "October 22 ran the other way" in bonds and "Today ran the other way" not in bonds


def test_a_missing_figure_carries_no_sign():
    dec = (SRC / "decide.js").read_text()
    assert "CRWV +${pctOf(" not in dec and 'fin(v) && v > 0 ? "+" : ""' in dec      # the crawl found "CRWV +n/a" on the Decide desk


# ---------------------------------------------------------------- 4. in a browser
@pytest.fixture(scope="module")
def built(tmp_path_factory):
    pytest.importorskip("playwright.sync_api")
    from buildout import assumptions, cli
    out = tmp_path_factory.mktemp("v58") / "site"
    subprocess.run([sys.executable, str(ROOT / "scripts" / "build_site.py"), str(ROOT / "site"), str(out)], check=True, capture_output=True, timeout=300)
    # reality.json as a run under this version writes it: the same file, with the two blocks the engine now computes
    latest, series = cli.reality_inputs(DATA)
    R = json.loads((out / "data" / "reality.json").read_text())
    R["checks"]["correlation"]["now"] = {"corr36": latest["corr"], "month": latest["month"], "source": "research (daily run)"}
    cc = assumptions.crisis_correlation(series)
    R["checks"]["crisis"] = {"series": cc, "status": "holds"}
    R["checks"]["hedge"]["now"] = latest["corr"]
    R["checks"]["hedge"]["status"] = "holds"
    (out / "data" / "reality_new.json").write_text(json.dumps(R))

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a, **k):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(out)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}", out
    srv.shutdown()
    shutil.rmtree(out, ignore_errors=True)


def _open(base, view, block=(), swap=None, slow=None, settle=9000):
    """Open the library straight on a view, as a deep link or a reload does."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 900})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        for name in block:
            pg.route(f"**/data/{name}.json", lambda route, request: route.abort())
        for name, body in (swap or {}).items():
            pg.route(f"**/data/{name}.json", lambda route, request, body=body: route.fulfill(status=200, content_type="application/json", body=body))
        if slow:
            def later(route, request):
                pg.wait_for_timeout(2500)
                route.continue_()
            pg.route(f"**/data/{slow}.json", later)
        pg.goto(f"{base}/library.html#{view}")
        pg.wait_for_timeout(settle)
        got = pg.evaluate("""(v) => {
          const el = document.querySelector('#view-' + v), vis = (e) => !!e && e.offsetParent !== null;
          return { badges: [...document.querySelectorAll('.snap-badge')].filter(vis).map((e) => e.textContent),
                   assets: [...document.querySelectorAll('#an-seg button')].map((x) => x.textContent), companies: [...document.querySelectorAll('#an-co-seg button')].map((x) => x.textContent),
                   crisis: vis(document.querySelector('#rt-crisis')) ? [...document.querySelectorAll('#rt-crisis tbody tr')].map((r) => r.innerText) : null,
                   tiles: [...(el ? el.querySelectorAll('.at-kpi b, .tile .v, .rt-kpi b') : [])].map((x) => x.textContent).slice(0, 8),
                   bad: el ? /NaN|undefined|\\[object|\\+n\\/a/.test(el.innerText) : true };
        }""", view)
        b.close()
    return {**got, "errs": errs}


def test_a_deep_link_to_technicals_shows_the_days_holdings_not_octobers_oil(built):
    base, out = built
    T = json.loads((DATA / "technicals.json").read_text())
    S = json.loads((DATA / "statements.json").read_text())
    for slow in (None, "technicals"):                                    # the file arriving late is the case that used to go wrong
        g = _open(base, "analysis", slow=slow)
        assert g["errs"] == [] and not g["bad"], (slow, g)
        assert g["assets"] == [a["name"].split(" (")[0] for a in T["assets"].values()], slow     # once each, in the file's order
        assert not {"Brent crude", "WTI crude", "VIX"} & set(g["assets"])
        assert g["companies"] == [k for k, c in S["companies"].items() if c["ok"]] and "CRWV" not in g["companies"]
        assert not [b for b in g["badges"] if b.startswith("Snapshot of")], (slow, g["badges"])


def test_without_its_file_the_desk_keeps_the_snapshot_and_says_so(built):
    base, out = built
    g = _open(base, "analysis", block=("technicals",))
    assert g["errs"] == [] and not g["bad"]
    assert g["assets"] == ["Brent crude", "WTI crude", "Henry Hub gas", "VIX"]          # the snapshot, once each
    assert any(b.startswith("Snapshot of") for b in g["badges"])                        # and labelled, because one of its two files is missing
    bent = json.loads((DATA / "technicals.json").read_text())
    first = next(iter(bent["assets"]))
    del bent["assets"][first]["readings"]
    g = _open(base, "analysis", swap={"technicals": json.dumps(bent)})
    assert g["errs"] == [] and g["assets"][0] == "Brent crude" and any(b.startswith("Snapshot of") for b in g["badges"])
    g = _open(base, "analysis", swap={"statements": json.dumps({"companies": {"AMZN": {"ok": True}}})})
    assert g["errs"] == [] and "CRWV" in g["companies"] and any(b.startswith("Snapshot of") for b in g["badges"])


def test_the_label_and_the_figures_always_agree_on_the_other_desks(built):
    """The check that would have caught v0.55's fault: whenever the snapshot label is off, the figures are the file's."""
    base, out = built
    L = json.loads((DATA / "labs.json").read_text())
    for slow in (None, "labs"):
        g = _open(base, "labs", slow=slow)
        assert g["errs"] == [] and not [b for b in g["badges"] if b.startswith("Snapshot of")]
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        pg.route("**/data/labs.json", lambda route, request: (pg.wait_for_timeout(2500), route.continue_()))
        pg.goto(f"{base}/library.html#labs")
        pg.wait_for_timeout(9000)
        text = pg.evaluate("() => document.querySelector('#view-labs').innerText")
        b.close()
    # the trend lab states the month its reading is for: it must be the daily file's month, not the snapshot's
    import calendar
    y, m = L["trend"]["now"]["date"].split("-")[:2]
    assert f"{calendar.month_abbr[int(m)]} {y}" in text or L["trend"]["now"]["date"] in text, text[:400]


def test_the_reality_desk_takes_the_file_only_when_it_is_whole(built):
    base, out = built
    old = _open(base, "reality")                                         # today's file, written before this version
    if json.loads((DATA / "reality.json").read_text())["checks"].get("crisis") is None:
        assert old["errs"] == [] and not old["bad"] and any(b.startswith("Snapshot of") for b in old["badges"])
    new = _open(base, "reality", swap={"reality": (out / "data" / "reality_new.json").read_text()})
    assert new["errs"] == [] and not new["bad"], new
    assert not [b for b in new["badges"] if b.startswith("Snapshot of")]
    assert new["crisis"] and len(new["crisis"]) == 5 and any(r.startswith("VIX") for r in new["crisis"])


def test_a_skipped_view_transition_is_not_an_error(built):
    """Moving on before a transition has run skips it; the browser rejects its promises and nothing caught them."""
    from playwright.sync_api import sync_playwright
    base, out = built
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 900})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f"{base}/library.html")
        pg.wait_for_timeout(8000)
        for _ in range(3):
            pg.evaluate("() => { ['labs', 'ml', 'bonds', 'reality', 'analysis', 'decide'].forEach((v) => { location.hash = v; }); }")
            pg.wait_for_timeout(700)
        shown = pg.evaluate("() => { const e = document.querySelector('#view-decide'); return !!e && e.offsetParent !== null; }")
        b.close()
    assert errs == [] and shown


# ---------------------------------------------------------------- 5. the notes
def test_the_release_is_written_down():
    import buildout
    assert buildout.__version__ >= "0.58.0"
    assert '["v0.58", "Dec 22, 2026"' in (SRC / "reference.js").read_text() and "Version 0.58:" in (ROOT / "CHANGELOG.md").read_text()
    assert "- v0.58:" in (ROOT / "docs" / "REFERENCE.md").read_text()
    fails = (SRC / "memos.js").read_text()
    assert '{ d: "2026-12-22", v: "v0.58"' in fails and "marked failed" in fails
