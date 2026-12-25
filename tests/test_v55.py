"""v0.55: old figures no longer pass as current ones.

An audit for stale data found three places that stated old figures in the voice of current ones:

1. a copy of the page that cannot load the day's files shows its built-in snapshot ("prices through Nov 5") and said
   nothing about it;
2. five library desks drew snapshots while the daily run wrote a newer file for each, which nothing read;
3. the README's results table was typed by hand and was three weeks and one restatement behind.

These tests pin the fixes: the notice (and when it must not show), the five desks reading their files only when the
file fits, and the README table being a function of the published record.
"""
from __future__ import annotations

import functools
import http.server
import importlib.util
import json
import shutil
import subprocess
import sys
import threading
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "site" / "src"
DATA = ROOT / "site" / "data"


def _memo():
    spec = importlib.util.spec_from_file_location("memo_v55", ROOT / "scripts" / "memo.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# ---------------------------------------------------------------- 1. the README's record table
def test_the_readme_table_is_what_the_published_record_gives():
    m = _memo()
    B, T, row = m.load()
    readme = (ROOT / "README.md").read_text()
    assert readme.count(m.README_START) == 1 and readme.count(m.README_END) == 1
    assert m.readme_text(readme, T) == readme                       # current, and writing it twice changes nothing
    block = readme[readme.index(m.README_START):readme.index(m.README_END)]
    P = T["pit"]["policies"]
    assert f"Figures are through {m.day(T['asof'])}" in block and "as of Nov 19" not in readme
    for name, net in [("The rule: hold what the limits allow", P["call"]["net"]), ("The nine stocks held in full", P["hold"]["net"]), ("Nasdaq-100", T["pit"]["bench"])]:
        assert f"| {name} | {m.spct(net['cagr'])} | {m.pct(net['maxdd'])} | {m.num(net['sharpe'])} |" in block
    if "call_short" in P:
        n = P["call_short"]["net"]
        assert f"| The rule with the index short | {m.spct(n['cagr'])} | {m.pct(n['maxdd'])} | {m.num(n['sharpe'])} |" in block


def test_the_table_follows_the_record_and_leaves_the_rest_of_the_readme_alone():
    m = _memo()
    B, T, row = m.load()
    readme = (ROOT / "README.md").read_text()
    T2 = json.loads(json.dumps(T))
    T2["asof"] = "2027-01-15"
    T2["pit"]["policies"]["call"]["net"]["cagr"] = 0.1234
    out = m.readme_text(readme, T2)
    assert "Figures are through Jan 15, 2027" in out and "+12.3%" in out
    i, j = readme.index(m.README_START), readme.index(m.README_END)
    assert out.startswith(readme[:i]) and out.endswith(readme[j:])  # nothing outside the two markers moves
    bare = readme.replace(m.README_START, "").replace(m.README_END, "")
    assert m.readme_text(bare, T2) == bare                           # no markers, no edit: the script never guesses where


def test_the_check_fails_when_the_table_drifts(tmp_path):
    m = _memo()
    B, T, row = m.load()
    memo, readme = tmp_path / "MEMO.md", tmp_path / "README.md"
    memo.write_text(m.render(B, T, row))
    readme.write_text((ROOT / "README.md").read_text())
    run = lambda: subprocess.run([sys.executable, str(ROOT / "scripts" / "memo.py"), "--out", str(memo), "--readme", str(readme), "--check"], capture_output=True, text=True, timeout=120)
    assert run().returncode == 0
    readme.write_text(readme.read_text().replace("| Nasdaq-100 |", "| Nasdaq-100 (typed by hand) |"))
    r = run()
    assert r.returncode == 1 and "record table" in r.stdout
    subprocess.run([sys.executable, str(ROOT / "scripts" / "memo.py"), "--out", str(memo), "--readme", str(readme)], check=True, capture_output=True, timeout=120)
    assert run().returncode == 0 and "typed by hand" not in readme.read_text()


def test_the_daily_run_commits_the_readme():
    wf = yaml.safe_load((ROOT / ".github" / "workflows" / "daily.yml").read_text())
    steps = [s for j in wf["jobs"].values() for s in j.get("steps", [])]
    commit = [s for s in steps if "git add site/data" in s.get("run", "")]
    assert len(commit) == 1 and "git add README.md" in commit[0]["run"]
    memo = [s for s in steps if "scripts/memo.py" in s.get("run", "")]
    assert len(memo) == 1 and "README" in memo[0]["name"]


# ---------------------------------------------------------------- 2. the page's own code
def test_the_five_desks_read_their_files_and_drop_the_snapshot_label_only_then():
    boot, badges = (SRC / "boot.js").read_text(), (SRC / "badges.js").read_text()
    assert 'const files = ["labs", "ml", "rl", "portfolio", "geometry", ' in boot and "files.map((n) => loadJSON(`data/${n}.json`" in boot      # v0.58 added three more
    for name, snap in [("labs", "SNAP14.labs"), ("ml", "SNAP15.ml"), ("rl", "SNAP16.rl"), ("portfolio", "SNAP20.portfolio"), ("geometry", "SNAP22.geometry")]:
        assert f'takeDaily("{name}", {snap}, ' in boot
    for name in ("labs", "ml", "portfolio", "geometry"):
        assert f"{name}: () => (LIVE.{name} ? null : " in badges
    # v0.58: technicals, statements and reality read their files too; v0.61: Bonds once its fund prices are current
    assert "bonds: () => (LIVE.bonds ? null : SNAP17.bonds.curve_meta.as_of)" in badges      # v0.61: the desk takes the daily file once its fund prices are current
    assert "is not in the shape its desk reads; the snapshot stays" in boot


def test_the_page_carries_no_second_stale_line():
    td = (SRC / "trackdesk.js").read_text()
    assert "business days old: the daily run has not logged a newer one" not in td     # the notice says it, once, on every view
    assert "const offline = LIVE.loaded === true && !LIVE.book;" in td and "const behind = !offline && now && shown" in td


# ---------------------------------------------------------------- 3. in a browser
@pytest.fixture(scope="module")
def built(tmp_path_factory):
    pytest.importorskip("playwright.sync_api")
    out = tmp_path_factory.mktemp("v55") / "site"
    subprocess.run([sys.executable, str(ROOT / "scripts" / "build_site.py"), str(ROOT / "site"), str(out)], check=True, capture_output=True, timeout=300)
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a, **k):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(out)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()
    shutil.rmtree(out, ignore_errors=True)


def _open(url, block=False, at=None, swap=None, wait="#hm-when", settle=8000):
    """The visible notice, the Home 'behind' line, the view's snapshot badge and any page errors."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 900})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        if block:
            pg.route("**/data/**", lambda r: r.abort())
        for name, body in (swap or {}).items():
            pg.route(f"**/data/{name}.json", lambda route, request, body=body: route.fulfill(status=200, content_type="application/json", body=body))
        if at:
            pg.clock.set_fixed_time(at)
        pg.goto(url)
        if wait:
            pg.wait_for_selector(wait, state="attached", timeout=20000)
        pg.wait_for_timeout(settle)
        got = pg.evaluate("""() => {
          const n = document.querySelector('#stale-note'), bh = document.querySelector('#hm-behind');
          const v = document.querySelector('.view.active, .view:not([hidden])');
          const bd = [...document.querySelectorAll('.snap-badge')].filter((e) => e.offsetParent !== null).map((e) => e.textContent);
          return { note: n && !n.hidden ? n.textContent : null, behind: bh && !bh.hidden ? bh.textContent : null, badges: bd, first: document.querySelector('#main').firstElementChild.id };
        }""")
        b.close()
    got["errs"] = errs
    return got


def _asof():
    return json.loads((DATA / "book.json").read_text())["asof"]


def _bdays_after(iso, n):
    import pandas as pd
    return (pd.Timestamp(iso) + pd.offsets.BDay(n)).strftime("%Y-%m-%dT18:00:00Z")


def test_a_current_page_carries_no_notice(built):
    for page in ("index.html", "library.html"):
        g = _open(f"{built}/{page}", at=_bdays_after(_asof(), 2), wait=None)
        assert g["errs"] == [] and g["note"] is None and g["behind"] is None, (page, g)


def test_a_copy_without_the_days_files_says_it_is_a_snapshot(built):
    for page in ("index.html", "library.html"):
        g = _open(f"{built}/{page}", block=True, wait=None)
        assert g["errs"] == [], (page, g)
        assert g["note"] and "could not load the day's files" in g["note"] and "snapshot built into the page: prices through Nov 5, 2026" in g["note"]
        assert "It is not today's call." in g["note"] and g["first"] == "stale-note"
        assert g["behind"] is None                                   # no "superseded by decision N" from the same old snapshot


def test_a_page_with_old_files_says_how_old(built):
    asof = _asof()
    three = _open(f"{built}/index.html", at=_bdays_after(asof, 3), wait=None)
    assert three["note"] is None and three["errs"] == []            # three business days is the mandate's limit, and inside it
    for page in ("index.html", "library.html"):
        g = _open(f"{built}/{page}", at=_bdays_after(asof, 4), wait=None)
        assert g["errs"] == [] and g["note"] and "4 business days ago" in g["note"] and "Treat this call as out of date." in g["note"], (page, g)
        assert "could not load" not in g["note"]


def test_the_labs_desk_reads_its_file_and_keeps_the_snapshot_when_the_file_does_not_fit(built):
    labs = json.loads((DATA / "labs.json").read_text())
    good = _open(f"{built}/library.html#labs", wait="#view-labs", settle=9000)
    assert good["errs"] == [] and not [b for b in good["badges"] if b.startswith("Snapshot of")], good
    broken = dict(labs)
    broken.pop("trend")
    bad = _open(f"{built}/library.html#labs", swap={"labs": json.dumps(broken)}, wait="#view-labs", settle=9000)
    assert bad["errs"] == [] and any(b.startswith("Snapshot of Sep 2026") for b in bad["badges"]), bad
    junk = _open(f"{built}/library.html#labs", swap={"labs": "[1, 2, 3]"}, wait="#view-labs", settle=9000)
    assert junk["errs"] == [] and any(b.startswith("Snapshot of Sep 2026") for b in junk["badges"]), junk


def test_the_summary_carries_no_date_at_the_top(built):
    """The top of the summary does not print "Prices through <date>": the page is rebuilt daily, and the notice is what
    speaks when it is not current. The library keeps its fuller provenance line, and each decision keeps its own date."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 900})
        pg.goto(f"{built}/index.html")
        pg.wait_for_selector("#hm-when", state="attached", timeout=20000)
        pg.wait_for_timeout(4000)
        top = pg.evaluate("() => ({ kicker: document.querySelector('.hm-kicker').innerText, line: document.querySelector('.hm-kicker').offsetParent !== null, foot: document.querySelector('.site-foot').innerText, shown: document.querySelector('#hm-asof').offsetParent !== null, when: document.querySelector('#hm-when').innerText })")
        pg.goto(f"{built}/index.html#today")
        pg.wait_for_timeout(4000)
        status = pg.evaluate("() => document.querySelector('#t7-status').innerText")
        pg.goto(f"{built}/library.html")
        pg.wait_for_timeout(5000)
        lib = pg.evaluate("() => { const e = document.querySelector('#hm-asof'); return e && e.offsetParent !== null ? e.innerText : null; }")
        b.close()
    assert top["kicker"].strip() == "" and not top["shown"] and not top["line"], top      # Dec 13: the name left too
    assert "prices through" in top["when"].lower()                   # the decision still names the session it was sized on
    assert "rices through" not in status and "data checks pass" in status, status
    assert lib is None or "prices through" in lib.lower()
    assert top["foot"].strip() == "Source code · LinkedIn", top     # the footer is the two links
    body = (SRC / "body.html").read_text()
    assert '<p class="hm-kicker" hidden><span id="hm-asof"></span></p>' in body   # no name, and no stale placeholder before the script runs
    assert 'class="ver"' not in body and 'class="hm-who"' not in body


# ---------------------------------------------------------------- 4. the notes
def test_the_release_is_written_down():
    import buildout
    assert buildout.__version__ >= "0.55.0"
    assert '["v0.55", "Dec 12, 2026"' in (SRC / "reference.js").read_text() and "Version 0.55:" in (ROOT / "CHANGELOG.md").read_text()
    assert "- v0.55:" in (ROOT / "docs" / "REFERENCE.md").read_text()
    fails = (SRC / "memos.js").read_text()
    assert '{ d: "2026-12-12", v: "v0.55"' in fails and "in the voice of current ones" in fails
