"""v0.59: the second false failure, and the pages brought in line with the hedge order.

1. The daily run was marked failed on Dec 23 and Dec 24 by the status check "Every file comes from the same run day",
   which compared calendar dates in UTC. The run that sets the call starts about 23:45 UTC and ends after midnight. The
   check now measures hours.
2. Three sentences still described the Treasury hedge as part of the call after v0.56 removed it: Today's call, the
   engine desk and the README (and the memo's method step with them).
3. The summary's Today's call printed "prices through <date>" at its top after Home lost the same line.
4. The notice for an old copy told the reader to check a run log that no page shows.
5. The README's counts and badges are checked against the repository, so they cannot drift again.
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

from buildout import status

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "site" / "src"
NAME = "Every file comes from the same run"


# ---------------------------------------------------------------- 1. a run that crosses midnight UTC is one run
def _status_for(tmp_path, times: dict[str, datetime]) -> dict:
    """The same-run check, for an output folder whose files were written at the given UTC times."""
    for name, when in times.items():
        p = tmp_path / name
        p.write_text(json.dumps({"schema": "test"}))
        t = when.replace(tzinfo=timezone.utc).timestamp()
        os.utime(p, (t, t))
    st = status.build_status(tmp_path, now=datetime(2026, 12, 24, 0, 50, tzinfo=timezone.utc))
    by = {c["name"]: c for c in st["checks"]}
    assert "Every file comes from the same run day" not in by       # the check that read dates is gone, not kept beside
    return by[NAME]


def test_a_run_that_starts_before_midnight_utc_and_ends_after_is_one_run(tmp_path):
    """Dec 23's run, as it happened: the checkout at 23:44 UTC, the last file at 00:43 UTC the next day."""
    c = _status_for(tmp_path, {"macro.json": datetime(2026, 12, 23, 23, 44), "book.json": datetime(2026, 12, 24, 0, 12),
                               "research.json": datetime(2026, 12, 24, 0, 43)})
    assert c["ok"], c


def test_a_file_left_from_an_earlier_run_is_still_caught(tmp_path):
    c = _status_for(tmp_path, {"macro.json": datetime(2026, 12, 22, 23, 50), "book.json": datetime(2026, 12, 24, 0, 12)})
    assert not c["ok"] and "hours apart" in c["detail"] and "2026-12-22T23:50Z" in c["detail"], c
    same_day = _status_for(tmp_path, {"macro.json": datetime(2026, 12, 24, 0, 5), "book.json": datetime(2026, 12, 24, 16, 40)})
    assert not same_day["ok"], "two runs on one UTC date are two runs: the old check passed this"


def test_the_limit_is_longer_than_the_job_may_run():
    import yaml
    wf = yaml.safe_load((ROOT / ".github" / "workflows" / "daily.yml").read_text())
    longest = max(j.get("timeout-minutes", 0) for j in wf["jobs"].values())
    assert longest and status.RUN_SPAN_HOURS * 60 > longest, (status.RUN_SPAN_HOURS, longest)
    assert status.RUN_SPAN_HOURS < 18, "short enough that the next day's run is a different run"


def test_the_published_run_passes_the_new_check():
    """The files GitHub published on Dec 24 carry their write times: 23:4x on Dec 23 to 00:4x on Dec 24."""
    st = json.loads((ROOT / "site" / "data" / "status.json").read_text())
    stamps = sorted(v["written_utc"] for v in st["files"].values() if v.get("written_utc"))
    if not stamps:
        pytest.skip("no write times in the published status")
    first, last = (datetime.strptime(s, "%Y-%m-%dT%H:%MZ") for s in (stamps[0], stamps[-1]))
    assert (last - first).total_seconds() / 3600 <= status.RUN_SPAN_HOURS, (stamps[0], stamps[-1])


# ---------------------------------------------------------------- 2. no page says Treasuries are in the call
RETIRED = ("Bonds return as the hedge", "Bonds come back as the hedge", "Min-variance TLT ratio when the regime allows it",
           "Treasuries are added only while they move opposite to stocks", "Bonds only when they hedge")


def test_no_page_says_treasuries_are_part_of_the_call():
    read = {"today7.js": (SRC / "today7.js").read_text(), "body.html": (SRC / "body.html").read_text(),
            "core.html": (ROOT / "site" / "core.html").read_text(), "README.md": (ROOT / "README.md").read_text(),
            "MEMO.md": (ROOT / "docs" / "MEMO.md").read_text(), "memo.py": (ROOT / "scripts" / "memo.py").read_text()}
    for name, text in read.items():
        for phrase in RETIRED:
            assert phrase not in text, (name, phrase)
    assert "stay out of the call until their tests earn a place" in read["README.md"] and "stay out of the call until their own tests" in read["MEMO.md"]
    assert "A Treasury ratio and crash cover are measured beside it and kept out of the call" in read["body.html"]


# ---------------------------------------------------------------- 3 and 4. what the summary shows
@pytest.fixture(scope="module")
def built(tmp_path_factory):
    pytest.importorskip("playwright.sync_api")
    out = tmp_path_factory.mktemp("v59") / "site"
    subprocess.run([sys.executable, str(ROOT / "scripts" / "build_site.py"), str(ROOT / "site"), str(out)], check=True, capture_output=True, timeout=300)

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a, **k):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(out)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()
    shutil.rmtree(out, ignore_errors=True)


def test_todays_call_has_no_date_at_its_top_and_no_retired_bond_sentence(built):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 900})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f"{built}/index.html#desk")
        pg.wait_for_selector("#t7-eyebrow", state="attached", timeout=20000)
        pg.wait_for_timeout(5000)
        core = pg.evaluate("() => ({ seen: document.querySelector('#t7-eyebrow').offsetParent !== null, eb: document.querySelector('#t7-eyebrow').innerText, change: (document.querySelector('.t7-change') || {}).innerText || '',"
                           " view: [...document.querySelectorAll('section')].filter((s) => s.offsetParent !== null).map((s) => s.innerText).join(' ') })")
        pg.goto(f"{built}/library.html#desk")
        pg.wait_for_timeout(6000)
        lib = pg.evaluate("() => ({ eb: document.querySelector('#t7-eyebrow').innerText, change: (document.querySelector('.t7-change') || {}).innerText || '' })")
        b.close()
    assert errs == [] and core["seen"], "Today's call is the view on screen"
    assert core["eb"].strip().lower() == "model book", core["eb"]                  # no "prices through", no date
    assert not re.search(r"prices through|\b20\d\d\b", core["eb"], re.I)
    assert "prices through" in lib["eb"].lower()                                    # the library keeps its fuller line
    for text in (core["change"], lib["change"]):
        assert "Bonds" not in text and "only when their own tests" in text, text
    assert "run log" not in core["view"].lower()


def test_the_old_copy_notice_names_nothing_the_page_does_not_show():
    boot = (SRC / "boot.js").read_text()
    assert "Check the run log" not in boot and "Treat this call as out of date." in boot


# ---------------------------------------------------------------- 5. the README, as a visitor reads it
def test_the_readme_counts_match_the_repository():
    readme = (ROOT / "README.md").read_text()
    files = len(list((ROOT / "tests").glob("test_*.py")))
    assert f"in {files} files on every push" in readme, files
    landing = (SRC / "landing.js").read_text()
    assert f"const TEST_FILES = {files};" in landing and f"and {files} test files" in (SRC / "body.html").read_text()
    lines = sum(len(p.read_text().splitlines()) for p in (ROOT / "buildout").rglob("*.py"))
    said = int(re.search(r"about ([\d,]+) lines of Python in `buildout/`", readme).group(1).replace(",", ""))
    assert abs(lines - said) < 2500, (lines, said)
    shown = int(re.search(r"const TESTS_PASSING = (\d+);", landing).group(1))
    about = int(re.search(r"about ([\d,]+) in \d+ files on every push", readme).group(1).replace(",", ""))
    assert abs(shown - about) < 100, (shown, about)
    assert "sixty-five desks" not in readme and len(readme.splitlines()) <= 80     # still one page (v0.49)


def test_the_readme_badges_point_at_workflows_that_exist():
    readme = (ROOT / "README.md").read_text()
    badges = re.findall(r"actions/workflows/([a-z]+\.yml)/badge\.svg", readme)
    assert sorted(badges) == ["ci.yml", "daily.yml"], badges
    for name in badges:
        assert (ROOT / ".github" / "workflows" / name).exists(), name


def test_nothing_a_visitor_reads_names_a_private_contact():
    private = ("Timmy", "Tim Greene", "Hollen" + "crest", "Pellizon")
    for rel in ("README.md", "CHANGELOG.md", "docs/MEMO.md", "docs/REFERENCE.md", "docs/TRADING.md", "paper/README.md",
                "site/core.html", "site/page.html"):
        text = (ROOT / rel).read_text()
        for name in private:
            assert name not in text, (rel, name)


# ---------------------------------------------------------------- the notes
def test_the_release_is_written_down():
    import buildout
    assert buildout.__version__ >= "0.59.0"
    assert '["v0.59", "Dec 24, 2026"' in (SRC / "reference.js").read_text() and "Version 0.59:" in (ROOT / "CHANGELOG.md").read_text()
    assert "- v0.59:" in (ROOT / "docs" / "REFERENCE.md").read_text()
    fails = (SRC / "memos.js").read_text()
    assert '{ d: "2026-12-24", v: "v0.59"' in fails and "crossed midnight" in fails
