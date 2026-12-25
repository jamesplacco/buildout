"""v0.60: the two months that fell back, and a VIX futures record that reaches the present.

1. January and February 2018 fell back to the simple limits because a VaR backtest report divided by zero on a history
   too short to test. A report that sizes nothing took the month's sizing down with it. It now says there is too little
   history, the two months are sized by the live rule, and the daily run restates the record once.
2. The crash-cover test stopped in March 2024, where the public futures record ends. It is continued from Cboe's own
   per-contract settlement files, all or nothing: a missing file, a file that is not its contract's, stale prices, or
   prices that disagree with the record where both exist leave the shorter record in place and say why.
3. The status report warns when a month falls back or the futures record cannot be continued.
"""
from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from buildout import book as B, cover, status

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "site" / "src"


# ---------------------------------------------------------------- 1. a history too short to backtest
def test_a_short_history_is_reported_not_divided_by_zero():
    rng = np.random.default_rng(1)
    for n, tested in ((280, False), (309, False), (311, True), (900, True)):
        r = pd.Series(rng.normal(0, 0.02, n), index=pd.bdate_range("2016-12-23", periods=n))
        k = B.kupiec(r, model="filtered")
        assert (k["days"] > 0) == tested, (n, k)
        if not tested:
            assert k["p"] is None and k["rate"] is None and "not enough history" in k["note"] and k["model"].startswith("walked-forward")
        assert B.kupiec(r)["days"] == n - 60                    # the normal model needs no quantile history and is unchanged


def test_the_book_builds_on_the_walk_forwards_first_months():
    """About 280 days of history, as at the end of January 2018: before v0.60 this raised ZeroDivisionError."""
    prices, ust, _ = B.synthetic(days=285, ipo_days=0)
    o = B.build(prices, ust)
    assert o["size"] > 0 and o["binding"] and o["var_backtest"]["filtered"]["days"] == 0 and o["var_backtest"]["normal"]["days"] > 0
    said = " ".join(B.summary(o))
    assert "filtered historical simulation has too little history to test yet" in said
    long = B.build(*B.synthetic(days=700)[:2])
    assert "breaches against" in " ".join(B.summary(long)) and "too little history" not in " ".join(B.summary(long))


def test_the_page_skips_a_backtest_that_has_no_days():
    assert '["normal", "filtered"].filter((k) => VB[k] && VB[k].days)' in (SRC / "book.js").read_text()


def test_the_record_is_restated_once_by_the_daily_run():
    wf = (ROOT / ".github" / "workflows" / "daily.yml").read_text()
    step = wf[wf.index("Restatement of the record for v0.60"):wf.index("- name: Investment memo and the README")]
    assert "hashFiles('site/data/restatement_v060.json') == ''" in step and "steps.record.outcome == 'success'" in step and "continue-on-error: true" in step
    base = re.search(r"--base ([0-9a-f]{40}) --version v0\.60 --out site/data/restatement_v060\.json --reason \"January and February 2018", step)
    assert base and f"git fetch --depth=1 origin {base.group(1)}" in step
    boot, desk = (SRC / "boot.js").read_text(), (SRC / "trackdesk.js").read_text()
    assert 'mf.data["restatement_v060.json"] ? loadJSON("data/restatement_v060.json")' in boot and "T.restated.revised4 = rs4" in boot
    assert "Revised a fourth time" in desk and "RS.revised4.policies.call.cagr[1]" in desk


# ---------------------------------------------------------------- 2. the futures record after March 2024
def _ym(d, k):
    return cover._add_months(d.year * 100 + d.month, k)


def _record(end="2024-03-27") -> pd.DataFrame:
    """A record in the public file's shape that stops at `end`: contracts two, three and four months out, a rising curve."""
    idx = pd.bdate_range("2023-06-01", end)
    lvl = pd.Series(16.0 + 2 * np.sin(np.arange(len(idx)) / 40), index=idx)
    return pd.DataFrame({"price": lvl + 0.6, "m_price": [float(_ym(d, 3)) for d in idx], "carry": lvl + 0.3, "m_carry": [float(_ym(d, 2)) for d in idx],
                         "forward": lvl + 0.9, "m_forward": [float(_ym(d, 4)) for d in idx]}, index=idx)


HOLIDAY = {202406: "2024-06-18"}        # Juneteenth fell on the usual Wednesday: Cboe's file is named for the Tuesday


def _cboe(rec: pd.DataFrame, end="2024-12-20", shift=0.0, drop=(), mislabel=()):
    """A stand-in for Cboe's file server: each contract's settles, agreeing with the record where the record prices it."""
    wide = cover.contracts(rec)
    asked = []

    def get(url):
        day = pd.Timestamp(url.rsplit("VX_", 1)[1][:-4])
        asked.append(str(day.date()))
        c = next((c for c in (cover._add_months(202312, k) for k in range(40)) if pd.Timestamp(HOLIDAY.get(c, cover.vix_expiry(c).date())) == day), None)
        if c is None or c in drop:
            raise RuntimeError(f"GET failed (HTTP 404, not found): {url}")
        days = pd.bdate_range(day - pd.Timedelta(days=270), min(day, pd.Timestamp(end)))
        px = pd.Series(17.0 + 0.3 * ((day - days).days / 30), index=days)
        if c in wide.columns:
            px.update(wide[c].dropna())
        lab_c = cover._add_months(c, 1) if c in mislabel else c
        y, m = divmod(lab_c, 100)
        lab = f"{cover.VX_CODES[m - 1]} ({cover.VX_MONTHS[m - 1]} {y})"
        return "Trade Date,Futures,Open,High,Low,Close,Settle,Change,Total Volume,EFP,Open Interest\n" + "\n".join(
            f"{t.date()},{lab},0.0000,{v:.4f},{v:.4f},0.0000,{v + shift:.4f},0,0,0,0" for t, v in px.items()) + "\n"

    get.asked = asked
    return get


def test_a_contract_file_is_read_only_as_its_own_contract():
    rec = _record()
    text = _cboe(rec)("x/VX_2024-07-17.csv")
    s = cover.parse_vx(text, 202407)
    assert s.index.is_monotonic_increasing and len(s) > 100 and 10 < s.iloc[-1] < 30
    with pytest.raises(ValueError, match="expected rows labelled 'Q \\(Aug 2024\\)'"):
        cover.parse_vx(text, 202408)                                              # July's file is not August's
    with pytest.raises(ValueError, match="not Cboe's settlement layout"):
        cover.parse_vx("DATE,VXTH\n03/31/2006,100\n", 202407)
    with pytest.raises(ValueError, match="do not read as a VIX future"):
        cover.parse_vx(text.replace(",17.", ",917."), 202407)


def test_the_file_named_for_the_tuesday_is_found_when_a_holiday_moves_the_date(tmp_path):
    get = _cboe(_record())
    s, last = cover.vx_contract(202406, tmp_path, pd.Timestamp("2024-12-24"), get)
    assert str(last.date()) == "2024-06-18" and get.asked == ["2024-06-19", "2024-06-18"] and s.index[-1] == last
    _, usual = cover.vx_contract(202407, tmp_path, pd.Timestamp("2024-12-24"), get)
    assert str(usual.date()) == "2024-07-17"


def test_the_record_is_continued_and_what_came_before_does_not_change(tmp_path):
    rec = _record()
    out = cover.extend_vix_futures(rec, cache=tmp_path, today="2024-12-24", get=_cboe(rec))
    ext = out.attrs["extended"]
    assert ext["record_to"] == "2024-03-27" and ext["from"] == "2024-03-28" and ext["to"] == "2024-12-20" and ext["overlap"]["median_gap"] < 1e-3
    assert out.loc[:"2024-03-27"].equals(rec)                                     # the record's own days, untouched
    day = out.loc["2024-10-15"]
    assert (day["m_carry"], day["m_price"], day["m_forward"]) == (202412.0, 202501.0, 202502.0)   # two, three and four months ahead
    assert out.attrs["expiry"][202406] == pd.Timestamp("2024-06-18")
    wide = cover.contracts(out)
    assert np.isfinite(wide.at[pd.Timestamp("2024-04-10"), 202405]), "a contract the day no longer follows is still priced, so an open option can be marked"
    # a tranche bought at the record's last month-end is marked on its own future through the join
    a, b = cover.vix_call_sleeve(rec), cover.vix_call_sleeve(out)
    assert len(b["purchases"]) > len(a["purchases"]) and len(b["pnl"]) == len(out)
    before = a["pnl"].loc[:"2024-01-30"]
    assert float((before - b["pnl"].reindex(before.index)).abs().max()) < 1e-12


@pytest.mark.parametrize("name, kw, today, says", [
    ("Cboe's prices are a different market", {"shift": 1.0}, "2024-12-24", "disagree where they overlap"),
    ("a contract month is missing", {"drop": (202409,)}, "2024-12-24", "VX 202409: no settlement file"),
    ("a file is another contract's", {"mislabel": (202410,)}, "2024-12-24", "expected rows labelled"),
    ("the newest settle is old", {"end": "2024-11-29"}, "2024-12-24", "too old for 2024-12-24"),
])
def test_the_extension_is_all_or_nothing(tmp_path, name, kw, today, says):
    rec = _record()
    with pytest.raises(Exception, match=says):
        cover.extend_vix_futures(rec, cache=tmp_path, today=today, get=_cboe(rec, **kw))


def test_a_failed_extension_leaves_the_record_and_says_why(tmp_path, monkeypatch):
    rec = _record()
    (tmp_path / "VIX.csv").write_text("x")
    monkeypatch.setattr("buildout.futures.parse_carver", lambda text: rec.copy())
    monkeypatch.setattr(cover, "extend_vix_futures", lambda f, **k: (_ for _ in ()).throw(RuntimeError("skipped: cdn.cboe.com failed")))
    f = cover.vix_futures(cache=tmp_path)
    assert f.equals(rec) and "cdn.cboe.com failed" in f.attrs["extension_error"]
    assert "extension_error" not in cover.vix_futures(cache=tmp_path, extend=False).attrs


def test_the_cover_block_says_where_its_futures_run_to(tmp_path):
    rec = _record("2024-03-27")
    out = cover.extend_vix_futures(rec, cache=tmp_path, today="2024-12-24", get=_cboe(rec))
    idx = pd.bdate_range("2023-06-01", "2024-12-20")
    q = pd.Series(0.0004, index=idx)
    vix = pd.Series(17.0, index=idx)
    for vxf, extended in ((out, True), (rec, False)):
        c = cover.build({"rule": q * 0.5, "hold": q}, q, vxf=vxf, vix=vix, traded_data=False)
        assert c["futures"]["to"] == str(vxf.index[-1].date()) and bool(c["futures"]["extended"]) == extended
        assert ("Cboe's per-contract settlement files" in c["sources"]["vix_futures"]) == extended
    assert any(n.startswith("2024: the August unwind") for n, _, _ in cover.EPISODES)
    note = (SRC / "book.js").read_text()
    assert "Cboe's own settlement files from there to ${isoNice(CV.futures.to)}" in note and "so the calls are tested to that day" in note


# ---------------------------------------------------------------- 3. the status report
def _status(tmp_path, track: dict) -> dict:
    (tmp_path / "track.json").write_text(json.dumps(track))
    t = datetime(2026, 12, 24, 0, 30, tzinfo=timezone.utc).timestamp()
    os.utime(tmp_path / "track.json", (t, t))
    st = status.build_status(tmp_path, now=datetime(2026, 12, 24, 0, 50, tzinfo=timezone.utc))
    return {c["name"]: c for c in st["checks"]}


def test_the_status_report_warns_on_a_fallback_month_and_a_short_futures_record(tmp_path):
    A, Bn = "Every month of the walk-forward was sized by the live rule", "The VIX futures behind the crash-cover test reach the present"
    base = {"asof": "2026-12-23", "members": {}, "pit": {"policies": {}}}
    bad = _status(tmp_path, {**base, "live_rule": {"months": 107, "fallbacks": 2, "errors": ["ZeroDivisionError: division by zero"]},
                             "cover": {"futures": {"to": "2024-03-27", "extended": None, "extension_error": "RuntimeError: skipped"}}})
    assert not bad[A]["ok"] and bad[A]["level"] == "warn" and "2 of 107 months" in bad[A]["detail"]
    assert not bad[Bn]["ok"] and bad[Bn]["level"] == "warn" and "the record ends 2024-03-27: RuntimeError: skipped" in bad[Bn]["detail"]
    good = _status(tmp_path, {**base, "live_rule": {"months": 107, "fallbacks": 0, "errors": []},
                              "cover": {"futures": {"to": "2026-12-23", "extended": {"from": "2024-03-28"}}}})
    assert good[A]["ok"] and good[Bn]["ok"]
    old = _status(tmp_path, {**base, "cover": {}})                                # a file from before v0.60 carries neither fact
    assert A not in old and Bn not in old


# ---------------------------------------------------------------- the notes
def test_the_release_is_written_down():
    import buildout
    assert buildout.__version__ == "0.60.0"
    assert '["v0.60", "Dec 24, 2026"' in (SRC / "reference.js").read_text() and "Version 0.60:" in (ROOT / "CHANGELOG.md").read_text()
    assert "- v0.60:" in (ROOT / "docs" / "REFERENCE.md").read_text()
    fails = (SRC / "memos.js").read_text()
    assert '{ d: "2026-12-24", v: "v0.60"' in fails and "divided by zero" in fails
    files = len(list((ROOT / "tests").glob("test_*.py")))
    assert f"const TEST_FILES = {files};" in (SRC / "landing.js").read_text() and f"in {files} files on every push" in (ROOT / "README.md").read_text()
