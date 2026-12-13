"""v0.50: a plainer site. One header bar (the name, text links, a search button), one Menu button on a phone, no
switch for the formulas, one footer, plain names for the library's desks; and two things the summary lacked: the
recent calls under today's, and the holdings on Book risk. The second source for the call's yields, which this
release also adds, is tested in test_yields_second_source.py."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "site" / "src"

OLD_NAMES = ["Swans", "The brain", "The mind", "Card room", "Legends", "Lenses", "Math lab", "ML lab", "Deep RL", "Edge lab", "Reading room", "Noteworthy",
             "The shortcut", "Reality check", "Under the hood", "Prop", "Physics", "Games"]
NEW_NAMES = ["Tail risk", "Shock transmission", "Knowledge base", "Decision theory", "Investor frameworks", "Influences", "Sizing mathematics", "Machine learning",
             "Reinforcement learning", "Signal discovery", "Sources read", "Emerging trends", "Computation", "Assumption checks", "Code and controls", "Trade sizing",
             "Physical constraints", "Game theory"]


def test_the_header_is_a_name_links_and_a_search_button():
    body, boot = (SRC / "body.html").read_text(), (SRC / "boot.js").read_text()
    head = body[body.index('<header class="topbar">'):body.index("</header>")]
    assert '<a class="brand" href="#home">Buildout</a>' in head, "a wordmark: no mark and no version tag"
    assert "lotus" not in head and 'class="ver"' not in head and "<kbd>" not in head
    assert 'id="math-toggle"' not in body and "Show the math" not in body and "Hide the math" not in body
    assert 'id="nav-open"' in head and 'aria-controls="site-nav"' in head and '<nav class="tabs" id="site-nav"' in head
    assert [m for m in re.findall(r'<button[^>]*id="([\w-]+)"', head)] == ["nav-open", "search-open", "map-open"]
    # no switch: the summary leaves the formulas out, the library shows them
    assert "function setMath" not in boot and "toggleMath" not in boot + (SRC / "views.js").read_text() + (SRC / "keys.js").read_text()
    assert 'document.documentElement.classList.toggle("math-on", !CORE);' in boot and "bo-math" not in boot
    assert "function wireNav()" in boot and '["Menu", wireNav]' in boot
    # one footer for the site; since Dec 13 it is the two links and nothing else
    assert re.search(r'<footer class="site-foot">\s*<p><a href="https://github.com/jamesplacco/buildout"[^>]*>Source code</a> · <a href="https://www.linkedin.com/in/james-placco/"[^>]*>LinkedIn</a></p>\s*</footer>', body)
    assert 'placeholder="Search the site"' in body


def test_the_chrome_is_one_set_of_rules_at_the_end_of_the_stylesheet():
    css = (SRC / "head.html").read_text()
    blk = css[css.index("v0.50: THE CHROME, REDONE"):css.rindex("</style>")]
    assert css.index("v0.50: THE CHROME, REDONE") > css.index("v0.49: the brief"), "it comes after every earlier header rule"
    assert "svg.lotus, .vmark, .hero-mark, .mark-end, .rosette, .rosette-end { display: none !important; }" in blk
    assert ".search-btn, .tool-btn, .nav-btn { height: 36px;" in blk and "border-radius: 6px" in blk
    assert ".btn, .hm-cta .btn {" in blk and "box-shadow: none" in blk and "translateY" not in blk and "999px" not in blk
    assert "@media (max-width: 860px)" in blk and ".topbar.nav-open .tabs { display: flex; }" in blk
    assert ".hm-hero h1 em" not in blk and "<em>" not in (SRC / "body.html").read_text().split('id="hm-title"')[1].split("</h1>")[0]


def test_library_desks_have_plain_names():
    names = (SRC / "views.js").read_text().split("const TAB_NAME = {")[1].split("};")[0]
    have = dict(re.findall(r'(\w+): "([^"]+)"', names))
    assert len(have) == 66, "every desk still has a name, and no address changed"
    for old in OLD_NAMES:
        assert old not in have.values(), old
    for new in NEW_NAMES:
        assert new in have.values(), new
    assert have["home"] == "Home" and have["desk"] == "Today's call" and have["book"] == "Book risk"
    boot = (SRC / "boot.js").read_text()
    assert '["workshop", "Theory and background",' in boot and '"Workshop"' not in boot
    body = (SRC / "body.html").read_text()
    assert "Library: the full research, fifty desks in seven sections" in body and "on seven shelves" not in body


def _node_has_playwright() -> bool:
    try:
        return subprocess.run(["node", "-e", "require('playwright')"], capture_output=True, timeout=60).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


PROBE = r"""
const { chromium } = require("playwright");
(async () => {
  const [core, full] = process.argv.slice(2);
  const b = await chromium.launch();
  const out = { errs: [] };
  const open = async (file, hash, w) => {
    const p = await b.newPage({ viewport: { width: w, height: 900 } });
    p.on("pageerror", (e) => out.errs.push(String(e).slice(0, 200)));
    await p.goto("file://" + file + "#" + hash, { waitUntil: "load" });
    await p.waitForTimeout(1300);
    return p;
  };
  const shown = (sel) => `[...document.querySelectorAll(${JSON.stringify(sel)})].filter((e) => e.getClientRects().length > 0).length`;
  const p = await open(core, "home", 1280);
  out.desktop = await p.evaluate(`({ brand: document.querySelector(".brand").textContent.trim(), toggle: !!document.getElementById("math-toggle"),
    mathOn: document.documentElement.classList.contains("math-on"), marks: ${shown("svg.lotus, .rosette")}, menuBtn: ${shown("#nav-open")},
    tabs: ${shown(".tabs a")}, foot: ${shown(".site-foot")}, h1: document.querySelector("#hm-title").textContent,
    caps: getComputedStyle(document.querySelector(".tabs a")).textTransform + "|" + getComputedStyle(document.querySelector(".tabs a")).fontVariantCaps,
    radius: [...new Set([...document.querySelectorAll("#view-home .btn, .search-btn")].map((e) => getComputedStyle(e).borderRadius))] })`);
  await p.click("#search-open"); await p.waitForTimeout(300);
  out.search = await p.evaluate(`({ open: !document.getElementById("palette").hidden, ph: document.getElementById("palette-q").placeholder })`);
  await p.keyboard.press("Escape");
  await p.evaluate(() => { location.hash = "desk"; }); await p.waitForTimeout(1000);
  out.recent = await p.evaluate(() => ({ h1: document.querySelector("#view-desk h1").textContent, rows: [...document.querySelectorAll("#t7-recent-tb tbody tr")].map((r) => [...r.cells].map((c) => c.textContent.trim())) }));
  await p.evaluate(() => { location.hash = "book"; }); await p.waitForTimeout(1000);
  out.hold = await p.evaluate(() => ({ rows: [...document.querySelectorAll("#bk-hold tbody tr")].map((r) => [...r.cells].map((c) => c.textContent.trim())), first: (document.querySelector("#view-book > section.section:not([data-brief-cut])") || {}).id }));
  await p.close();
  const m = await open(core, "home", 390);
  out.phone = { before: await m.evaluate(`({ tabs: ${shown(".tabs a")}, btn: ${shown("#nav-open")}, over: document.documentElement.scrollWidth > innerWidth + 1 })`) };
  await m.click("#nav-open"); await m.waitForTimeout(250);
  out.phone.open = await m.evaluate(`({ tabs: ${shown(".tabs a")}, exp: document.getElementById("nav-open").getAttribute("aria-expanded"), label: document.getElementById("nav-open").textContent,
    tall: Math.min(...[...document.querySelectorAll(".tabs a")].map((a) => a.getBoundingClientRect().height)) })`);
  await m.click('.tabs a[href="#track"]'); await m.waitForTimeout(700);
  out.phone.after = await m.evaluate(`({ tabs: ${shown(".tabs a")}, view: [...document.querySelectorAll("section.view")].filter((v) => !v.hidden).map((v) => v.id), exp: document.getElementById("nav-open").getAttribute("aria-expanded"), over: document.documentElement.scrollWidth > innerWidth + 1 })`);
  await m.close();
  const q = await open(full, "library", 1280);
  out.lib = await q.evaluate(`({ mathOn: document.documentElement.classList.contains("math-on"), toggle: !!document.getElementById("math-toggle"), marks: ${shown("svg.lotus, .rosette")},
    names: [...document.querySelectorAll("#lib-grid a")].map((a) => (a.querySelector("b, strong, .lib-name") || a).textContent.trim().split("\\n")[0]), text: document.querySelector("#view-library").innerText })`);
  console.log(JSON.stringify(out));
  await b.close();
})();
"""


@pytest.fixture(scope="module")
def pages(tmp_path_factory):
    if not shutil.which("node") or not _node_has_playwright():
        pytest.skip("no browser here; the daily build's site check covers the pages")
    js = tmp_path_factory.mktemp("v50") / "probe.js"
    js.write_text(PROBE)
    r = subprocess.run(["node", str(js), str(ROOT / "site" / "core.html"), str(ROOT / "site" / "page.html")], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout)


def test_the_header_in_a_browser(pages):
    assert pages["errs"] == []
    d = pages["desktop"]
    assert d["brand"] == "Buildout" and d["toggle"] is False and d["mathOn"] is False and d["marks"] == 0
    assert d["tabs"] == 6 and d["menuBtn"] == 0 and d["foot"] == 1
    assert d["caps"] == "none|normal", "sentence case, not capitals"
    assert d["radius"] == ["6px"], "every button is one shape"
    assert d["h1"] == "A model portfolio of nine AI stocks, sized each day by its risk limits."
    assert pages["search"] == {"open": True, "ph": "Search the site"}
    lib = pages["lib"]
    assert lib["mathOn"] is True and lib["toggle"] is False and lib["marks"] == 0, "the library shows its formulas, with no switch"
    for new in ("Tail risk", "Shock transmission", "Decision theory", "Investor frameworks"):
        assert new in lib["text"], new
    for old in ("Swans", "The brain", "Card room", "Legends", "Workshop"):
        assert not re.search(r"(^|\n)" + re.escape(old) + r"(\n|$)", lib["text"]), old


def test_one_menu_button_on_a_phone(pages):
    ph = pages["phone"]
    assert ph["before"] == {"tabs": 0, "btn": 1, "over": False}, "closed: no links, one button, nothing wider than the screen"
    assert ph["open"]["tabs"] == 6 and ph["open"]["exp"] == "true" and ph["open"]["label"] == "Close" and ph["open"]["tall"] >= 44
    assert ph["after"]["tabs"] == 0 and ph["after"]["view"] == ["view-track"] and ph["after"]["exp"] == "false" and ph["after"]["over"] is False, "a choice opens the page and closes the menu"


def test_the_recent_calls_and_the_holdings(pages):
    rec = pages["recent"]["rows"]
    assert 2 <= len(rec) <= 8 and all(len(r) == 6 for r in rec)
    size = lambda r: int(r[2].rstrip("%"))
    assert f"Hold {size(rec[0])}% of full size" in pages["recent"]["h1"], "the newest row is the call in the headline"
    for new, old in zip(rec, rec[1:]):                      # newest first: each change is this size less the one before
        d = size(new) - size(old)
        want = "unchanged" if d == 0 else f"{'+' if d > 0 else chr(0x2212)}{abs(d)} pt{'' if abs(d) == 1 else 's'}"
        assert new[5] == want, (new, old)
    hold = pages["hold"]["rows"]
    assert pages["hold"]["first"] == "bk-hold-s" and len(hold) == 9
    assert sum(int(r[2].rstrip("%")) for r in hold) == 100 and abs(sum(int(r[3].rstrip("%")) for r in hold) - 100) <= 3
    assert {r[1] for r in hold} == {"MSFT", "AMZN", "GOOGL", "NVDA", "META", "TSLA", "AVGO", "ORCL", "SPCX"}
    assert [int(r[2].rstrip("%")) for r in hold] == sorted((int(r[2].rstrip("%")) for r in hold), reverse=True), "largest weight first"


def test_version_notes_and_the_failure_log():
    import buildout
    assert buildout.__version__ >= "0.50.0"
    assert '["v0.50", "Dec 4, 2026"' in (SRC / "reference.js").read_text() and "Version 0.50:" in (ROOT / "CHANGELOG.md").read_text()
    log = [line for line in (SRC / "memos.js").read_text().splitlines() if 'v: "v0.50"' in line]
    assert len(log) == 1 and "The call stopped for four sessions" in log[0] and "FRED" in log[0]
    desc = re.search(r'<meta name="description" content="([^"]*)">', (SRC / "head.html").read_text()).group(1)
    assert desc.startswith("Buildout: a model portfolio of nine AI stocks") and "brain" not in desc and "prop trading" not in desc
    for p in ("tests/test_v50.py", "tests/test_yields_second_source.py"):
        low = (ROOT / p).read_text().lower()
        for b in (chr(0x2014), "inter" "section", "load" "-bearing"):
            assert b not in low, (p, b)
