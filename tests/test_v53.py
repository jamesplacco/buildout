"""v0.53: the rule sized at every close, which is how the live call is made.

The record sets the size once a month. The memo's own test said the volatility limit was due for rework on that
record (over 20% in 11% of one-year windows), and said the record could not show whether the daily call would have
stayed inside. These tests hold what answers that: a size-only path that is build()'s own arithmetic, the daily
path and its policy in the walk-forward, the comparison (evaluate.cadence), and the pages that state the result.
No network, no keys.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from buildout import book as bk, evaluate as ev, track

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "site" / "src"
LIMITS = {"vol": bk.VOL_TARGET, "es": bk.ES_BUDGET, "dd": bk.MAX_DD}


@pytest.fixture(scope="module")
def world():
    return bk.synthetic(days=700)


# ---------------------------------------------------------------- 1. the faster recursion is the same recursion
def test_the_volatility_recursion_is_unchanged_to_the_last_bit():
    rng = np.random.default_rng(7)
    for n in (5, 19, 20, 21, 400, 2500):
        x = pd.Series(rng.normal(0.0005, 0.02, n), index=pd.bdate_range("2017-01-03", periods=n))
        x.iloc[n // 2] = np.nan if n > 20 else x.iloc[n // 2]              # a gap, as real series have
        got = bk.ewma_vol(x)
        y = x.dropna()                                                     # the recursion as it was written before v0.53
        v = np.empty(len(y))
        v[0] = float(np.var(y.iloc[:20])) if len(y) >= 20 else float(y.iloc[0] ** 2)
        for i in range(1, len(y)):
            v[i] = bk.EWMA_LAMBDA * v[i - 1] + (1 - bk.EWMA_LAMBDA) * y.iloc[i - 1] ** 2
        assert got.index.equals(y.index) and np.array_equal(got.to_numpy(), np.sqrt(v)), n


def test_size_only_is_the_builds_own_size(world):
    prices, ust, _ = world
    full = bk.build(prices, ust)
    lean = bk.size_only(prices, ust)
    assert lean["size"] == full["size"] and lean["binding"] == full["binding"] and lean["sizes"] == full["sizes"] and lean["asof"] == full["asof"]
    assert lean["vol"] == full["risk"]["vol"] and lean["es95"] == full["at_full"]["es95"] and lean["cash_rate"] == full["limits"]["cash_rate"]
    assert set(lean) == {"asof", "size", "binding", "sizes", "vol", "es95", "drift", "cash_rate"}       # the size, and nothing else build() computes
    cut = {k: v.iloc[:-40] for k, v in prices.items()}                    # and on an earlier close
    assert bk.size_only(cut, ust)["size"] == bk.build(cut, ust)["size"]
    src = (ROOT / "buildout" / "book.py").read_text()
    assert src.count("S = _size(I, book)") == 2                           # build() and size_only() share one function


# ---------------------------------------------------------------- 2. the daily path
def test_the_daily_path_sizes_each_close_on_what_was_known_then(world):
    prices, ust, _ = world
    cal = pd.to_datetime(prices["qqq"]["date"])
    days = list(cal.iloc[-6:-1])
    members = {y: list(bk.BOOK) for y in range(2015, 2030)}
    D = track.daily_rule_path(prices, ust, members, days, workers=1)
    assert list(D.index) == days and D["ok"].all() and D.attrs["asked"] == D.attrs["done"] == 5
    t = days[2]
    cut = {k: v[v.iloc[:, 0].astype(str) <= str(t.date())] for k, v in prices.items()}
    book = {m.upper(): 1.0 / len(bk.BOOK) for m in bk.BOOK}
    assert D.loc[t, "size"] == bk.size_only(cut, ust.loc[:str(t.date())], book)["size"] and D.loc[t, "asof"] == str(t.date())
    assert D["size"].nunique() > 1                                        # the size moves from one close to the next


def test_the_daily_path_stops_at_its_budget_and_says_how_far_it_got(world, monkeypatch):
    prices, ust, _ = world
    days = list(pd.to_datetime(prices["qqq"]["date"]).iloc[-9:-1])
    members = {y: list(bk.BOOK) for y in range(2015, 2030)}
    monkeypatch.setattr(track, "_dr_one", lambda job: {"date": job[0], "size": 0.5, "binding": "vol_target", "asof": job[0], "ok": True})
    ticks = iter(range(0, 1000, 10))
    D = track.daily_rule_path(prices, ust, members, days, workers=1, budget_s=25, clock=lambda: next(ticks))
    assert D.attrs["asked"] == 8 and 0 < D.attrs["done"] < 8 and len(D) == D.attrs["done"]
    none = track.daily_rule_path(prices, ust, members, days, workers=1, budget_s=-1, clock=lambda: 0)
    assert len(none) == 0 and none.attrs["done"] == 0


def _series(n=900, seed=5):
    idx = pd.bdate_range("2017-06-01", periods=n)
    rng = np.random.default_rng(seed)
    vol = np.where((np.arange(n) > 500) & (np.arange(n) < 560), 0.05, 0.016)       # a volatile stretch inside one month and the next
    r = pd.Series(rng.normal(0.0008, vol), index=idx)
    q = pd.Series(rng.normal(0.0004, 0.011, n), index=idx)
    cash = pd.Series(0.03 / 252, index=idx)
    bond = pd.Series(rng.normal(0.0001, 0.006, n), index=idx)
    return r, q, bond, cash


def test_a_daily_path_that_holds_the_monthly_size_is_the_monthly_record():
    r, q, bond, cash = _series()
    W0 = track.walk_forward(r, q, bond, cash)
    held = W0["held"]["size"]
    # the size held on day t, written as a decision at the close of t-1: the daily record must then equal the monthly one
    dec = held.shift(-1).dropna()
    first = W0["decisions"].index[0]
    daily = pd.DataFrame({"size": pd.concat([pd.Series({first: float(W0["decisions"]["size"].iloc[0])}), dec]), "ok": True})
    daily = daily[~daily.index.duplicated(keep="last")].sort_index()
    W = track.walk_forward(r, q, bond, cash, daily=daily)
    a, b = W["policies"]["call"][1], W["policies"]["call_daily"][1]
    assert a.index.equals(b.index) and np.allclose(a.to_numpy(), b.to_numpy(), atol=1e-15)
    assert W["policies"]["call_daily"][2]["days_fell_back"] == 0 and W["policies"]["call_daily"][2]["days_sized"] == len(a)
    assert "call_daily" not in W0["policies"]                             # nothing changes unless the path is given


def test_a_day_the_rule_could_not_size_holds_the_monthly_size_and_is_counted():
    r, q, bond, cash = _series()
    W0 = track.walk_forward(r, q, bond, cash)
    idx = W0["held"].index
    daily = pd.DataFrame({"size": 0.31, "ok": True}, index=r.index)
    daily.loc[idx[100:110], "ok"] = False                                 # ten closes the rule failed on
    W = track.walk_forward(r, q, bond, cash, daily=daily)
    meta = W["policies"]["call_daily"][2]
    assert meta["days_fell_back"] == 10 and meta["days_sized"] == len(idx) - 10
    assert meta["avg_gross"] == pytest.approx((0.31 * (len(idx) - 10) + float(W0["held"]["size"].loc[idx[101:111]].sum())) / len(idx), abs=1e-9)


# ---------------------------------------------------------------- 3. the comparison
def _cadence(daily_size):
    r, q, bond, cash = _series()
    W0 = track.walk_forward(r, q, bond, cash)
    sig = (r.rolling(10).std() * math.sqrt(252)).bfill()
    size = daily_size(sig, W0)
    W = track.walk_forward(r, q, bond, cash, daily=pd.DataFrame({"size": size, "ok": True}))
    return ev.cadence(W, LIMITS), W


def test_cadence_reports_both_versions_and_applies_the_memos_line():
    C, W = _cadence(lambda sig, W0: (0.12 / sig).clip(upper=1.0))        # a daily rule that cuts as soon as volatility rises
    for key in ("monthly", "daily"):
        assert {"cagr", "vol", "sharpe", "maxdd", "calibration", "turnover_yr", "avg_size", "cost_yr"} <= set(C[key])
        assert C[key]["calibration"]["vol"]["limit"] == bk.VOL_TARGET
    assert C["daily"]["days_fell_back"] == 0 and C["daily"]["avg_abs_size_change"] > 0
    assert C["daily"]["turnover_yr"] > C["monthly"]["turnover_yr"] and C["daily"]["cost_yr"] > C["monthly"]["cost_yr"]       # trading every day costs more
    assert C["daily"]["calibration"]["vol"]["worst_year"] < C["monthly"]["calibration"]["vol"]["worst_year"]
    assert set(C["daily_vs_monthly"]) >= {"sharpe", "cagr", "maxdd", "days"} and C["rework"]["line"] == 0.05
    assert C["rework"]["due"] is (C["daily"]["calibration"]["vol"]["share_above"] > 0.05 or C["daily"]["calibration"]["drawdown"]["share_above"] > 0.05)
    # the size each version held, session by session, for the chart; and where they were furthest apart
    held = W["held"]
    assert len(C["sizes"]) == len(held) and C["sizes"][0][0] == str(held.index[0].date()) and C["sizes"][-1][0] == str(held.index[-1].date())
    assert all(abs(row[1] - round(float(held["size"].iloc[i]), 4)) < 1e-12 for i, row in list(enumerate(C["sizes"]))[::97])
    g = C["largest_gap"]
    assert abs(g["monthly"] - g["daily"]) == pytest.approx(max(abs(r[1] - r[2]) for r in C["sizes"]), abs=1e-4)
    hot, _ = _cadence(lambda sig, W0: pd.Series(1.0, index=sig.index))    # a daily rule that never cuts: the limit is exceeded
    assert hot["rework"]["due"] and "volatility" in hot["rework"]["limits"]
    k = hot["buffer"]["size_multiple"]
    assert 0 < k < 1 and k == pytest.approx(bk.VOL_TARGET / hot["daily"]["calibration"]["vol"]["worst_year"]) and hot["buffer"]["in_sample"] is True


# ---------------------------------------------------------------- 4. the record's wiring
def test_the_record_asks_for_the_daily_path_only_when_told_and_leaves_out_a_partial_one():
    src = (ROOT / "buildout" / "track.py").read_text()
    assert "cadence: bool = False" in src and "cadence=not a.no_cadence" in (ROOT / "buildout" / "cli.py").read_text()
    assert 'if not out["daily_rule"]["complete"]:' in src and "daily = None" in src       # part of a path is not a record
    assert 'out["cadence"] = evaluate.cadence(' in src and "DAILY_BUDGET_S = 20 * 60" in src
    wf = yaml.safe_load((ROOT / ".github" / "workflows" / "daily.yml").read_text())
    rec = [s for s in wf["jobs"]["run"]["steps"] if s.get("id") == "record"][0]
    assert rec["timeout-minutes"] >= 45 and rec["timeout-minutes"] * 60 > 2 * track.DAILY_BUDGET_S and "--no-cadence" not in rec["run"]
    assert '"cadence", "daily_rule"' in (SRC / "boot.js").read_text()


# ---------------------------------------------------------------- 5. the memo and the page
def _K(share, worst, eps=()):
    return {"days": 2226, "years": 8.8, "held": share == 0, "held_count": 3 if share == 0 else 2, "budget_used": {"vol": worst / 0.2, "month": 0.69, "drawdown": 0.93},
            "vol": {"limit": 0.20, "realized": 0.16, "worst_year": worst, "median_year": 0.16, "share_above": share, "windows": 1975, "held": share == 0, "episodes": list(eps)},
            "month": {"limit": 0.12, "realized": 0.083, "worst": 0.199, "share_above": 0.005, "windows": 2206, "held": True},
            "drawdown": {"limit": 0.25, "worst_year": 0.232, "p95_year": 0.216, "median_year": 0.15, "share_above": 0.0, "windows": 95, "whole_record": 0.232, "held": True}}


def _C(share, worst):
    side = lambda k, turn, cagr: {"cagr": cagr, "vol": 0.16, "sharpe": 0.77, "maxdd": 0.23, "y2022": -0.2, "calibration": k, "turnover_yr": turn, "avg_size": 0.49, "cost_yr": 0.004}  # noqa: E731
    d = {"diff": -0.004, "lo": -0.012, "hi": 0.005, "share_positive": 0.2, "resampled_median": -0.004}
    return {"schema": 1, "monthly": side(_K(0.112, 0.214), 1.9, 0.150), "daily": {**side(_K(share, worst), 4.6, 0.146), "days_sized": 2226, "days_fell_back": 0, "avg_abs_size_change": 0.004},
            "daily_vs_monthly": {"days": 2226, "sharpe": {**d, "diff": -0.01, "lo": -0.06, "hi": 0.04, "distinguishable": False}, "cagr": d, "maxdd": {**d, "holds_when_resampled": False}},
            "rework": {"line": 0.05, "due": share > 0.05, "limits": ["volatility"] if share > 0.05 else [], "monthly_due": True},
            "buffer": {"size_multiple": min(1.0, 0.2 / worst), "in_sample": True}}


def test_the_memo_applies_its_test_to_the_rule_as_it_is_run():
    sys.path.insert(0, str(ROOT / "scripts"))
    import memo
    B, T, row = memo.load(ROOT)
    T = json.loads(json.dumps(T))
    if not T.get("evaluation"):
        pytest.skip("the published record has no evaluation yet")
    T["evaluation"]["calibration"] = _K(0.112, 0.214)
    T["cadence"] = _C(0.02, 0.205)                                        # inside the line when sized daily
    text = memo.render(B, T, row)
    assert "### Sized every day, as the live call is" in text and "| Every day (the live call) | 20.5% | 2% |" in text and "| Once a month (the record) | 21.4% | 11% |" in text
    assert "**The volatility limit passes that test at the cadence the call is made.**" in text and "due for rework" not in text
    assert "The monthly record is outside the line (11% of windows, 21.4%)" in text and "overshot by up to 2%" in text
    assert "Daily sizing changed the return by −0.4 pts a year after costs" in text and "not distinguishable from zero" in text
    T["cadence"] = _C(0.09, 0.212)                                        # still outside when sized daily
    text = memo.render(B, T, row)
    assert "**By that test the volatility limit is due for rework.** Sized every day, as the live call is, realized volatility was still over 20% in 9% of one-year windows, at worst 21.2% (sized monthly: 11%, 21.4%)." in text
    assert "Every size 6% smaller would have kept every window inside" in text and "where a test starts, not a setting" in text and "passes that test" not in text
    T["cadence"] = _C(0.0, 0.19)
    assert "Sized every day, realized volatility stayed inside 20% in every one-year window, at worst 19.0%. The monthly record" in memo.render(B, T, row)
    T.pop("cadence")                                                      # no daily record yet: the v0.52 wording stands
    assert "the record cannot show whether the daily call would have stayed inside" in memo.render(B, T, row)


def test_the_page_draws_the_cadence_section_from_the_record():
    js = (SRC / "trackdesk.js").read_text()
    assert 'evalSection("tr-cad", "The cadence", "Does it hold when the rule is sized every day?", "tr-cal-t")' in js
    for needle in ("Once a month (the record)", "Every day (the live call)", "Sizing every day does not bring volatility inside", "a place to start a test, not a setting",
                   "The headline record on this page stays the monthly one", "the next section sizes the same rule every day",
                   'name: "Sized once a month"', 'name: "Sized every day"', "Share of full size held, session by session", "They were furthest apart on"):
        assert needle in js, needle
    boot = (SRC / "boot.js").read_text()
    assert '"tr-cal-t", "tr-cad-t", "tr-surv-t"' in boot and '"tr-cad-t": "The cadence"' in boot


def test_the_cadence_section_renders_in_a_browser(tmp_path):
    pw = pytest.importorskip("playwright.sync_api")
    T = json.loads((ROOT / "site" / "data" / "track.json").read_text())
    if not T.get("evaluation"):
        pytest.skip("the published record has no evaluation yet")
    import shutil
    import subprocess
    out = tmp_path / "site"
    subprocess.run([sys.executable, str(ROOT / "scripts" / "build_site.py"), str(ROOT / "site"), str(out)], check=True, capture_output=True, timeout=300)
    T["cadence"] = _C(0.02, 0.205)
    days = pd.bdate_range("2019-01-02", periods=300)
    T["cadence"]["sizes"] = [[str(d.date()), 0.5 if i < 150 else 0.3, round(0.5 - 0.2 * min(1.0, max(0.0, (i - 120) / 30)), 4)] for i, d in enumerate(days)]
    T["cadence"]["largest_gap"] = {"date": str(days[149].date()), "monthly": 0.5, "daily": 0.3067}
    (out / "data" / "track.json").write_text(json.dumps(T))
    import functools
    import http.server
    import threading
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(out)))
    srv.RequestHandlerClass.log_message = lambda *a, **k: None
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        with pw.sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_page(viewport={"width": 1280, "height": 900})
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"http://127.0.0.1:{srv.server_address[1]}/index.html#track")
            pg.wait_for_selector("#tr-cad-s", timeout=20000)
            txt = pg.inner_text("#tr-cad-s")
            pg.wait_for_selector("#tr-cad-chart svg path", timeout=10000)
            lines = pg.eval_on_selector_all("#tr-cad-chart svg path", "els => els.filter(e => (e.getAttribute('d') || '').length > 400).length")
            b.close()
    finally:
        srv.shutdown()
        shutil.rmtree(out, ignore_errors=True)
    assert not errs, errs
    assert "Does it hold when the rule is sized every day?" in txt and "Every day (the live call)" in txt and "20.5%" in txt
    assert "inside the one window in twenty" in txt and "where the monthly record is outside it" in txt and "4.6x NAV" in txt
    assert lines >= 2 and "They were furthest apart on" in txt and "50% held by the monthly version, 31% by the daily one" in txt


# ---------------------------------------------------------------- 6. the notes
def test_the_release_is_written_down():
    import buildout
    assert buildout.__version__ >= "0.53.0"
    assert '["v0.53", "Dec 10, 2026"' in (SRC / "reference.js").read_text() and "Version 0.53:" in (ROOT / "CHANGELOG.md").read_text()
    assert "- v0.53:" in (ROOT / "docs" / "REFERENCE.md").read_text()
    page = (ROOT / "site" / "core.html").read_text()
    assert '<span class="ver">v0.5' in page
