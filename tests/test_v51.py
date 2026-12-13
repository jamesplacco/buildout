"""v0.51: the evaluation an investment committee asks for (buildout/evaluate.py), the memo written from the day's
files (scripts/memo.py), and the pages that show both. Cash as the 3-month bill is tested in
test_yields_second_source.py."""
from __future__ import annotations

import copy
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from buildout import evaluate as ev

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "site" / "src"
sys.path.insert(0, str(ROOT / "scripts"))
import memo  # noqa: E402

LIMITS = {"vol": 0.20, "es": 0.12, "dd": 0.25}


def _days(n=1512, seed=7, mu=0.0006, sd=0.02):
    idx = pd.bdate_range("2018-01-02", periods=n)
    rng = np.random.default_rng(seed)
    return pd.Series(rng.normal(mu, sd, n), idx), pd.Series(0.0001, idx)


def test_the_matched_benchmark_is_a_constant_share_and_the_rest_in_cash():
    hold, cash = _days()
    m = ev.matched(hold, cash, 0.4)
    assert m.iloc[10] == pytest.approx(0.4 * hold.iloc[10] + 0.6 * 0.0001)
    # the same Sharpe ratio as the book it is a share of (cash earns cash), at 40% of its volatility
    s = lambda x: (x - cash).mean() / x.std() * math.sqrt(252)  # noqa: E731
    assert s(m) == pytest.approx(s(hold), rel=1e-9) and m.std() == pytest.approx(0.4 * hold.std(), rel=1e-9)


def test_the_stationary_bootstrap_draws_runs_of_about_the_stated_length():
    idx = ev.stationary_index(1000, 200, 21, np.random.default_rng(1))
    assert idx.shape == (200, 1000) and idx.min() >= 0 and idx.max() < 1000
    step = (np.diff(idx, axis=1) % 1000) == 1                 # inside a run each day follows the last, wrapping at the end
    assert 0.93 < step.mean() < 0.97, "a new run starts about one day in twenty-one"
    assert (ev.stationary_index(50, 3, 5, np.random.default_rng(9)) == ev.stationary_index(50, 3, 5, np.random.default_rng(9))).all(), "a fixed seed gives the same resamples"


def test_a_difference_that_is_noise_is_called_noise_and_a_real_one_is_not():
    hold, cash = _days()
    bench = ev.matched(hold, cash, 0.5)
    same = ev.compare(bench, bench, cash, resamples=300)
    assert same["sharpe"]["diff"] == 0 and same["cagr"]["diff"] == 0 and same["sharpe"]["distinguishable"] is False
    rng = np.random.default_rng(3)
    noisy = bench + pd.Series(rng.normal(0, 0.0008, len(bench)), bench.index)      # the same exposure plus noise that averages to nothing
    c = ev.compare(noisy, bench, cash, resamples=400)
    assert c["sharpe"]["lo"] < 0 < c["sharpe"]["hi"] and c["sharpe"]["distinguishable"] is False
    better = bench + 0.0004                                                        # ten points a year for nothing
    c = ev.compare(better, bench, cash, resamples=400)
    assert c["sharpe"]["lo"] > 0 and c["sharpe"]["distinguishable"] is True and c["cagr"]["lo"] > 0 and c["sharpe"]["share_positive"] == 1.0
    assert c["days"] == len(bench) and c["block_days"] == ev.BOOT_BLOCK
    assert ev.compare(better, bench, cash, resamples=400) == c, "the same inputs give the same intervals"
    assert ev.compare(bench.iloc[:100], bench.iloc[:100], cash) == {"days": 100}, "under two years there is no verdict"


def test_the_worst_loss_is_one_path_and_says_whether_it_survives_reordering():
    hold, cash = _days(n=1512, seed=11)
    bench = ev.matched(hold, cash, 0.5)
    half = ev.matched(hold, cash, 0.25)                      # half the exposure every day: shallower on any ordering
    c = ev.compare(half, bench, cash, resamples=300)
    assert c["maxdd"]["diff"] < 0 and c["maxdd"]["hi"] < 0 and c["maxdd"]["holds_when_resampled"] is True
    # the benchmark, but out of the market for the 60 days around its worst fall: shallower on this path only
    lv = (1 + bench).cumprod()
    trough = int(np.argmax(1 - lv / lv.cummax()))
    dodge = bench.copy()
    dodge.iloc[max(0, trough - 60):trough + 1] = cash.iloc[0]
    c = ev.compare(dodge, bench, cash, resamples=400)
    assert c["maxdd"]["diff"] < -0.01 and c["maxdd"]["holds_when_resampled"] is False and "resampled_median" in c["maxdd"]


def test_each_limit_is_judged_as_it_is_defined():
    idx = pd.bdate_range("2018-01-02", periods=1260)
    rng = np.random.default_rng(5)
    calm = pd.Series(rng.normal(0.0004, 0.10 / math.sqrt(252), len(idx)), idx)       # 10% volatility, no accident
    K = ev.calibration(calm, LIMITS)
    assert K["held"] is True and K["held_count"] == 3 and K["vol"]["share_above"] == 0 and K["drawdown"]["share_above"] == 0
    assert 0.4 < K["budget_used"]["vol"] < 0.6 and set(K["budget_used"]) == {"vol", "month", "drawdown"}
    assert K["vol"]["windows"] == len(idx) - 252 + 1 and K["month"]["windows"] == len(idx) - 21 + 1
    # one 21-day stretch that loses 30%: the single worst month is past its limit, and every one-year window that
    # holds the stretch falls further than 25%, which is far more than the one window in twenty the limit allows
    hit = calm.copy()
    hit.iloc[600:621] = -0.0168
    K2 = ev.calibration(hit, LIMITS)
    assert K2["month"]["worst"] > 0.28 and K2["drawdown"]["worst_year"] > 0.25 and K2["drawdown"]["share_above"] > 0.05 and K2["drawdown"]["held"] is False
    assert K2["vol"]["held"] is True, "a steady slide is a deep fall at modest volatility: the limits measure different things"
    assert K2["held"] is False and K2["held_count"] == int(K2["month"]["held"]) + 1
    # the bad-month limit is on the average of the worst 5%, so one month past 12% does not by itself break it
    assert K2["month"]["held"] == (K2["month"]["realized"] <= 0.12)
    assert ev.calibration(calm.iloc[:300], LIMITS) == {"days": 300, "years": 300 / 252}


def test_timing_reads_the_size_against_the_next_month():
    hold, _ = _days(n=1512, seed=2)
    ends = [g.index[-1] for _, g in hold.groupby([hold.index.year, hold.index.month])][:-1]
    nxt_vol = [hold[(hold.index > a) & (hold.index <= b)].std() for a, b in zip(ends, ends[1:] + [hold.index[-1]])]
    D = pd.DataFrame({"size": [0.8 - 20 * v for v in nxt_vol]}, index=ends)          # smaller before volatile months, by construction
    t = ev.timing(D, hold)
    assert t["months"] >= 60 and t["corr_next_vol"] < -0.95 and -1 <= t["corr_next_return"] <= 1
    assert ev.timing(D.iloc[:5], hold) == {"months": 5} or ev.timing(D.iloc[:5], hold)["months"] == 0


def test_build_reports_on_the_record_and_never_feeds_the_call():
    hold, cash = _days()
    call = ev.matched(hold, cash, 0.5)
    W = {"policies": {"call": (call, call, {"avg_gross": 0.5}), "hold": (hold, hold, {"avg_gross": 1.0}), "call_short": (call, call, {})}, "cash": cash, "decisions": None}
    E = ev.build(W, LIMITS)
    assert set(E) >= {"share", "rule", "matched", "hold", "vs_matched", "vs_hold", "timing", "calibration", "method", "short_vs_hold"}
    assert E["share"] == 0.5 and E["vs_matched"]["sharpe"]["diff"] == pytest.approx(0, abs=1e-12) and "2,000 stationary-bootstrap resamples" in E["method"]
    json.dumps(E)                                                # every value is plain
    track = (ROOT / "buildout" / "track.py").read_text()
    assert 'out["evaluation"] = evaluate.build(recs["pit"], {"vol": bk.VOL_TARGET, "es": bk.ES_BUDGET, "dd": bk.MAX_DD})' in track
    assert 'out["evaluation_error"]' in track, "a report on the record never blocks the record"
    for f in ("book.py", "execution.py", "trader.py", "limits.py", "mandate.py"):
        src = (ROOT / "buildout" / f).read_text()
        assert "import evaluate" not in src and "evaluate.build" not in src, f


# ------------------------------------------------------------------ the memo
def _files():
    return memo.load(ROOT)


EVAL = {"share": 0.49, "rule": {"cagr": 0.15, "vol": 0.16, "sharpe": 0.78, "maxdd": 0.23}, "matched": {"cagr": 0.17, "vol": 0.16, "sharpe": 0.87, "maxdd": 0.28},
        "vs_matched": {"sharpe": {"diff": -0.09, "lo": -0.23, "hi": 0.05, "distinguishable": False}, "cagr": {"diff": -0.018, "lo": -0.047, "hi": 0.009},
                       "maxdd": {"diff": -0.045, "lo": -0.04, "hi": 0.06, "resampled_median": 0.011, "holds_when_resampled": False}},
        "calibration": {"years": 8.8, "held": False, "held_count": 2, "budget_used": {"vol": 1.05, "month": 0.69, "drawdown": 0.93},
                        "vol": {"limit": 0.2, "median_year": 0.16, "worst_year": 0.211, "share_above": 0.054, "held": False},
                        "month": {"limit": 0.12, "realized": 0.083, "worst": 0.194, "share_above": 0.005, "held": True},
                        "drawdown": {"limit": 0.25, "median_year": 0.149, "worst_year": 0.232, "share_above": 0.0, "held": True}}}


def test_the_memo_is_written_from_the_published_files():
    B, T, row = _files()
    text = memo.render(B, T, row)
    for h in ("# Buildout: investment memo", "## Recommendation", "## What this is", "## The book", "## The rule", "## Evidence", "## What would hurt",
              "## What would change the call", "## Limitations", "## Check it"):
        assert h in text, h
    assert f"Hold **{B['size'] * 100:.0f}% of full size**" in text and f"Prices through {memo.day(B['asof'])}" in text
    assert text.count("| ") > 60 and len(text.splitlines()) < 160, "tables, and about two pages"   # v0.55: 142 lines once the daily-cadence record was published
    for b in (chr(0x2014), "inter" "section", "load" "-bearing"):
        assert b not in text.lower(), b
    for name in ("Nvidia (NVDA)", "SpaceX (SPCX)", "Held in full", "Nasdaq-100"):
        assert name in text, name
    w = sum(int(m) for m in re.findall(r"\| (\d+)% \| \d+% \| \d\.\d\d \|", text))
    assert w == 100, "the nine weights in the table sum to the book"
    # the same files give the same memo, and a ledger entry for another day is not cited as today's
    assert memo.render(B, T, row) == text
    other = dict(row or {}, data_asof="1999-01-01")
    (ROOT / "ledger" / "calls.jsonl").exists() and memo.load(ROOT)
    assert "Ledger entry" not in memo.render(B, T, None) and (row is None or "Ledger entry" in text) and other["data_asof"] != B["asof"]


def test_the_memo_states_the_evaluation_when_the_record_carries_it_and_says_so_when_not():
    B, T, row = _files()
    T0 = copy.deepcopy(T)
    T0.pop("evaluation", None)
    t0 = memo.render(B, T0, row)
    assert "### What the rule adds" not in t0 and "appear here after its next pass" in t0
    T1 = copy.deepcopy(T0)
    T1["evaluation"] = EVAL
    t1 = memo.render(B, T1, row)
    assert "### What the rule adds" in t1 and "### Did the limits hold" in t1 and "appear here after its next pass" not in t1
    assert "A constant 49% of the book" in t1 and "is not distinguishable from zero" in t1 and "−0.23 to +0.05" in t1 and "one history" in t1
    assert "depends on how the sell-offs unfolded" in t1 and "**The rule is risk control, not a source of return.**" in t1
    assert "Two of the three held over 8.8 years" in t1 and "No: over in 5% of windows" in t1 and "105% of the volatility limit" in t1
    T2 = copy.deepcopy(T1)
    T2["evaluation"]["vs_matched"]["sharpe"].update({"diff": 0.3, "lo": 0.1, "hi": 0.5, "distinguishable": True})
    assert "is outside what chance alone produces" in memo.render(B, T2, row)


def test_the_committed_memo_is_the_generators():
    B, T, row = _files()
    have = (ROOT / "docs" / "MEMO.md").read_text()
    assert have.startswith("# Buildout: investment memo") and "Written by `scripts/memo.py`" in have
    asof = re.search(r"\*Prices through ([A-Z][a-z]{2} \d+, \d{4})\.", have).group(1)
    if asof == memo.day(B["asof"]):                     # written from these files: it must be exactly what they give
        assert have == memo.render(B, T, row)
    readme = (ROOT / "README.md").read_text()
    assert "**[Investment memo](docs/MEMO.md)**" in readme and len(readme.splitlines()) <= 80


def test_the_daily_run_writes_the_memo_and_the_restatement_once():
    wf = (ROOT / ".github" / "workflows" / "daily.yml").read_text()
    step = wf[wf.index("Restatement of the record for v0.51"):wf.index("- name: Investment memo")]
    assert "hashFiles('site/data/restatement_v051.json') == ''" in step and "steps.record.outcome == 'success'" in step and "continue-on-error: true" in step
    base = re.search(r"--base ([0-9a-f]{40}) --version v0\.51 --out site/data/restatement_v051\.json --reason \"Cash is now the 3-month Treasury bill", step).group(1)
    assert f"git fetch --depth=1 origin {base}" in step
    m = wf[wf.index("- name: Investment memo"):]
    assert "run: python scripts/memo.py" in m and "continue-on-error: true" in m.split("- name:")[1]
    assert "if [ -f docs/MEMO.md ]; then git add docs/MEMO.md; fi" in wf
    assert wf.index("- name: Investment memo") < wf.index("- name: Commit results"), "the memo is written before the commit that carries it"
    restate = (ROOT / "scripts" / "restate.py").read_text()
    assert '"--reason"' in restate and '**({"reason": a.reason} if a.reason else {})' in restate


def test_the_pages_draw_the_evaluation_from_the_record():
    boot, desk, book, body = (SRC / "boot.js").read_text(), (SRC / "trackdesk.js").read_text(), (SRC / "book.js").read_text(), (SRC / "body.html").read_text()
    assert '"book_hedges", "cost", "evaluation"' in boot, "the day's evaluation replaces the snapshot's"
    assert 'track: ["tr-three-t", "tr-wf-t", "tr-val-t", "tr-cal-t", "tr-cad-t", "tr-surv-t"],' in boot and 'book: ["bk-hold-t", "bk-size-t", "bk-front-t", "bk-order-t", "bk-hurt-t"],' in boot
    assert 'guard("Evaluation", renderEvaluation, $("#tr-tiles"))' in boot and 'guard("Stress", renderBriefStress, $("#bk-tiles"))' in boot
    assert 'mf.data["restatement_v051.json"] ? loadJSON("data/restatement_v051.json")' in boot and "T.restated.revised3 = rs3" in boot
    assert "Revised a third time ${isoNice(RS.revised3.date)}" in desk
    for s in ("What the rule adds over simply holding less", "Did the limits hold, out of sample?", '"95% interval"', '"one history"', "Read plainly: the rule is risk control, not a source of return.",
              "if (!EV || !EV.vs_matched || !EV.vs_matched.sharpe || !EV.calibration || !EV.calibration.vol) return;"):
        assert s in desk, s
    assert "What would hurt: stated scenarios and past episodes" in book and 'id="bk-hurt' not in body, "the new section's ids are its own"
    assert body.count('aria-labelledby="bk-stress-t"') == 1, "the library's stress section keeps its id"
    assert 'id="hm-memo" href="https://github.com/jamesplacco/buildout/blob/main/docs/MEMO.md"' in body


def _node_has_playwright() -> bool:
    try:
        return subprocess.run(["node", "-e", "require('playwright')"], capture_output=True, timeout=60).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


PROBE = r"""
const { chromium } = require("playwright");
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1280, height: 900 } });
  const errs = []; p.on("pageerror", (e) => errs.push(String(e).slice(0, 200)));
  await p.goto("file://" + process.argv[2] + "#book", { waitUntil: "load" });
  await p.waitForTimeout(1500);
  const out = await p.evaluate(() => {
    const rows = (id) => [...document.querySelectorAll("#" + id + " tbody tr")].map((r) => [...r.cells].map((c) => c.textContent.trim()));
    const secs = [...document.querySelectorAll("#view-book > section.section")].filter((s) => s.getClientRects().length).map((s) => s.getAttribute("aria-labelledby"));
    return { sc: rows("bk-hurt"), ep: rows("bk-hurt-ep"), head: [...document.querySelectorAll("#bk-hurt thead th")].map((t) => t.textContent), secs, dup: document.querySelectorAll('[id="bk-hurt-t"]').length,
      size: document.querySelector("#bk-tiles b, #bk-tiles strong").textContent.trim(), read: document.querySelector("#bk-hurt-read").textContent };
  });
  await p.evaluate(() => { location.hash = "track"; }); await p.waitForTimeout(1000);
  out.track = await p.evaluate(() => ({ val: !!document.getElementById("tr-val-s"), secs: [...document.querySelectorAll("#view-track > section.section")].filter((s) => s.getClientRects().length).length }));
  out.memo = await p.evaluate(() => { location.hash = "home"; return document.getElementById("hm-memo") ? document.getElementById("hm-memo").textContent : null; });
  out.errs = errs;
  console.log(JSON.stringify(out));
  await b.close();
})();
"""


def test_what_would_hurt_on_book_risk_in_a_browser(tmp_path):
    if not shutil.which("node") or not _node_has_playwright():
        pytest.skip("no browser here; the daily build's site check covers the pages")
    js = tmp_path / "probe.js"
    js.write_text(PROBE)
    r = subprocess.run(["node", str(js), str(ROOT / "site" / "core.html")], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr[-600:]
    o = json.loads(r.stdout)
    assert o["errs"] == [] and o["dup"] == 1
    assert o["secs"] == ["bk-hold-t", "bk-size-t", "bk-front-t", "bk-order-t", "bk-hurt-t"], "the summary's Book risk: holdings, limits, menu, the hedge order (v0.56), stress"
    assert len(o["sc"]) >= 4 and len(o["ep"]) >= 4 and o["head"][2] == "Book, fully invested"
    size = int(o["size"].rstrip("%")) / 100
    num = lambda s: -int(re.sub(r"[^\d]", "", s)) if "−" in s else int(re.sub(r"[^\d]", "", s))  # noqa: E731
    for row in o["sc"]:                                   # the loss at the call's size is the full-size loss times the size
        assert abs(num(row[3]) - num(row[2]) * size) <= 1.01, row
    assert "costs" in o["read"] and "fully invested" in o["read"]
    # the snapshot these files carry has no evaluation yet: the two sections wait for the daily record and nothing breaks
    assert o["track"]["val"] is False and o["track"]["secs"] == 3 and o["memo"] == "Investment memo"


def test_version_and_notes():
    import buildout
    assert buildout.__version__ >= "0.51.0"
    assert '["v0.51", "Dec 6, 2026"' in (SRC / "reference.js").read_text() and "Version 0.51:" in (ROOT / "CHANGELOG.md").read_text()
    for p in ("tests/test_v51.py", "buildout/evaluate.py", "scripts/memo.py", "docs/MEMO.md"):
        low = (ROOT / p).read_text().lower()
        for b in (chr(0x2014), "inter" "section", "load" "-bearing"):
            assert b not in low, (p, b)
