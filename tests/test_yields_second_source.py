"""v0.50: the call's yields have a second source. On Dec 2 and Dec 3, 2026 home.treasury.gov refused the daily run;
the cached file aged past the limit and the call stopped for four sessions with nothing else wrong. FRED republishes
the same three series, so book.treasury() now reads them there when the Treasury's site does not answer."""
from __future__ import annotations

import json
import os

import pandas as pd
import pytest

from buildout import book as bk
from buildout.data import fred_source, http


def _cache(path, last="2026-11-27", bill=True):
    """A yields file as the run caches it. bill=False is a file written before v0.51, with no 3-month series."""
    idx = pd.bdate_range("2026-11-02", last)
    cols = {"DGS3MO": 4.30, "DGS2": 4.60, "DGS10": 4.90, "DGS20": 5.30} if bill else {"DGS2": 4.60, "DGS10": 4.90, "DGS20": 5.30}
    path.write_text(json.dumps({"source": "US Treasury", "series": list(cols), "from": str(idx[0].date()), "to": str(idx[-1].date()),
                                "dates": [str(d.date()) for d in idx], **{k: [v] * len(idx) for k, v in cols.items()}}))
    os.utime(path, (0, 0))                          # older than a day: a refresh is due


def _fred(last="2026-12-02"):
    idx = pd.bdate_range("2026-11-02", last)
    return {"DGS3MO": pd.Series(4.34, index=idx), "DGS2": pd.Series(4.86, index=idx), "DGS10": pd.Series(5.07, index=idx), "DGS20": pd.Series(5.46, index=idx)}


@pytest.fixture()
def treasury_down(monkeypatch):
    def get(url, *a, **k):
        assert "home.treasury.gov" in url
        raise RuntimeError("GET failed (403) after 3 tries")
    monkeypatch.setattr(http, "get", get)


def test_fred_fills_in_when_the_treasury_does_not_answer(tmp_path, treasury_down, monkeypatch):
    path = tmp_path / "ust.json"
    _cache(path)
    F = _fred()
    monkeypatch.setattr(fred_source, "fetch", lambda sid: F[sid])
    u = bk.treasury(path)
    assert str(u.index[-1].date()) == "2026-12-02", "the file now reaches FRED's newest day"
    assert u.loc["2026-11-27", "DGS2"] == 4.60, "what the Treasury printed is kept as printed"
    assert u.loc["2026-11-30", "DGS2"] == 4.86 and u.loc["2026-12-02", "DGS20"] == 5.46, "FRED fills only what comes after"
    assert bk.TREASURY_STATUS["source"] == "fred" and bk.TREASURY_STATUS["error"] is None
    assert "home.treasury.gov did not answer" in bk.TREASURY_STATUS["note"] and "2026-12-02" in bk.TREASURY_STATUS["note"]
    assert "FRED" in json.loads(path.read_text())["source"], "the cache says where its rows came from"


def test_with_no_file_in_hand_fred_supplies_the_whole_history(tmp_path, treasury_down, monkeypatch):
    F = _fred()
    monkeypatch.setattr(fred_source, "fetch", lambda sid: F[sid])
    u = bk.treasury(tmp_path / "none.json", start_year=2026)
    assert list(u.columns) == ["DGS3MO", "DGS2", "DGS10", "DGS20"] and str(u.index[0].date()) == "2026-11-02" and bk.TREASURY_STATUS["source"] == "fred"


def test_both_down_the_old_file_is_used_and_the_run_says_so(tmp_path, treasury_down, monkeypatch):
    path = tmp_path / "ust.json"
    _cache(path)
    monkeypatch.setattr(fred_source, "fetch", lambda sid: (_ for _ in ()).throw(RuntimeError("fred down")))
    u = bk.treasury(path)
    assert str(u.index[-1].date()) == "2026-11-27" and bk.TREASURY_STATUS["source"] == "cache"
    assert "refresh failed" in bk.TREASURY_STATUS["error"] and "FRED also failed" in bk.TREASURY_STATUS["error"]
    # and with nothing in hand the first failure is the one raised
    with pytest.raises(RuntimeError, match="403"):
        bk.treasury(tmp_path / "none.json")


def test_fred_with_nothing_newer_does_not_count_as_a_refresh(tmp_path, treasury_down, monkeypatch):
    path = tmp_path / "ust.json"
    _cache(path)
    F = _fred(last="2026-11-27")
    monkeypatch.setattr(fred_source, "fetch", lambda sid: F[sid])
    bk.treasury(path)
    assert bk.TREASURY_STATUS["source"] == "cache" and "FRED also failed: ValueError" in bk.TREASURY_STATUS["error"]


def test_cash_is_the_three_month_bill_and_an_old_file_is_completed(tmp_path, treasury_down, monkeypatch):
    """v0.51: cash is the 3-month bill. A file cached before then has no bill column: it is read again in full, and
    when the Treasury does not answer FRED supplies the column for the days the file already holds."""
    path = tmp_path / "ust.json"
    _cache(path, bill=False)
    assert bk.cash_series(bk._read_treasury(path)) == "DGS2", "with no bill series in hand the 2-year yield stands in"
    F = _fred(last="2026-11-27")                       # nothing newer, but it has the bill
    monkeypatch.setattr(fred_source, "fetch", lambda sid: F[sid])
    u = bk.treasury(path)
    assert bk.TREASURY_STATUS["source"] == "fred" and bk.cash_series(u) == "DGS3MO"
    assert u.loc["2026-11-27", "DGS3MO"] == 4.34 and u.loc["2026-11-27", "DGS2"] == 4.60, "the bill is filled in; what the Treasury printed is kept"
    dates = pd.bdate_range("2026-11-20", "2026-11-27")
    c = bk.cash_returns(u, dates)
    assert c.iloc[-1] == pytest.approx(0.0434 * 1 / 365), "one day of cash at the bill's yield"
    assert "3-month Treasury bill" in " ".join(bk.LIMITATIONS) and "a bill rate is the right series" not in " ".join(bk.LIMITATIONS)

