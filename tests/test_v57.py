"""v0.57: the crash cover, beside traded prices.

v0.56 tested the cover with modelled option prices and kept it out of the call for that reason. Cboe publishes two
indices that hold the S&P 500 with this kind of cover and are priced from the options that traded: VXTH (one-month
VIX calls) and PPUT (a one-month put struck 5% under the index). The daily run now reads both, takes the S&P 500 with
dividends off each, and sets the result beside the model.

Nobody reads these figures before they are published, so the tests here are mostly about refusal: a file that is
not exactly what Cboe's files look like, or a base that is not the S&P 500 with dividends, publishes nothing.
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

import numpy as np
import pandas as pd
import pytest

from buildout import cover

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "site" / "src"
FALLS = [("2008-09-12", "2008-11-20", -0.40), ("2020-02-19", "2020-03-23", -0.34), ("2021-12-31", "2022-12-30", -0.18)]


def _base() -> pd.Series:
    """An S&P 500 with dividends: a steady climb, three falls, 2008 at exactly -37% and 2013 at +32.4%."""
    idx = pd.bdate_range("2004-12-31", "2026-12-11")
    r = pd.Series(0.00045, index=idx)
    for a, b, fall in FALLS:
        w = (idx > a) & (idx <= b)
        r[w] = (1 + fall) ** (1 / w.sum()) - 1
    lv = (1 + r).cumprod()
    for year, want in ((2008, -0.37), (2013, 0.324)):
        y = (idx.year == year)
        k = (1 + want) * lv[idx <= f"{year - 1}-12-31"].iloc[-1] / lv[y].iloc[-1]
        adj = pd.Series(1.0, index=idx)
        adj[y] = k ** (np.arange(1, y.sum() + 1) / y.sum())
        adj[idx > f"{year}-12-31"] = k
        lv = lv * adj
    return lv


def _index(base: pd.Series, start: str, cost: float, pays: dict[str, float]) -> pd.Series:
    """The base less `cost` a year, plus a payoff spread over each named fall (points of return), from 100 at `start`."""
    idx = pd.bdate_range(start, base.index[-1])
    r = base.pct_change().reindex(idx).fillna(0.0003) - cost / 252
    for a, b, _ in FALLS:
        w = (idx > a) & (idx <= b)
        r[w] += pays.get(a, 0.0) / w.sum()
    lv = (1 + r).cumprod()
    return lv / lv.iloc[0] * 100


def _csv(name: str, s: pd.Series) -> str:
    return f"DATE,{name}\n" + "\n".join(f"{d:%m/%d/%Y},{v:.6f}" for d, v in s.items()) + "\n"


@pytest.fixture(scope="module")
def world():
    base = _base()
    vxth = _index(base, "2006-03-31", 0.030, {"2008-09-12": 0.20, "2020-02-19": 0.55})
    pput = _index(base, "1986-06-30", 0.022, {"2008-09-12": 0.15, "2020-02-19": 0.20, "2021-12-31": 0.03})
    return {"base": base, "texts": {"vix_call": _csv("VXTH", vxth), "put": _csv("PPUT", pput)}, "vxth": vxth, "pput": pput}


# ---------------------------------------------------------------- 1. the file is exactly Cboe's, or it is refused
def test_a_cboe_file_is_read_as_published(world):
    s = cover.parse_cboe(world["texts"]["vix_call"], "VXTH", ("2006-03-31", 100.0), 4000)
    assert str(s.index[0].date()) == "2006-03-31" and s.iloc[0] == 100.0 and len(s) == len(world["vxth"])
    assert s.iloc[-1] == pytest.approx(world["vxth"].iloc[-1], abs=1e-5)
    assert cover.parse_cboe("﻿" + world["texts"]["put"], "PPUT", ("1986-06-30", 100.0), 9000).index[0] == pd.Timestamp("1986-06-30")
    assert cover.CBOE.format("VXTH") == "https://cdn-api.cboe.com/api/global/us_indices/daily_prices/VXTH_History.csv"


@pytest.mark.parametrize("why,edit", [
    ("another file's header", lambda t: t.replace("DATE,VXTH", "Date,Close", 1)),
    ("an error page", lambda t: "<html><body>Access denied</body></html>"),
    ("nothing", lambda t: ""),
    ("a history cut short", lambda t: "\n".join(t.splitlines()[:900]) + "\n"),
    ("a first row that is not the base date", lambda t: t.replace("03/31/2006,100.000000\n", "", 1)),
    ("a base value that is not 100", lambda t: t.replace("03/31/2006,100.000000", "03/31/2006,1000.000000", 1)),
    ("a row that is not a number", lambda t: t.replace(t.splitlines()[2000], t.splitlines()[2000].split(",")[0] + ",n/a", 1)),
    ("a day twice", lambda t: t.replace(t.splitlines()[3000] + "\n", (t.splitlines()[3000] + "\n") * 2, 1)),
    ("dates in another order", lambda t: "DATE,VXTH\n" + "\n".join(reversed(t.splitlines()[1:])) + "\n"),
    ("a level ten times the day before", lambda t: t.replace(t.splitlines()[2500], t.splitlines()[2500].split(",")[0] + ",99999.0", 1)),
    ("another date format", lambda t: t.replace("03/31/2006", "2006-03-31", 1)),
])
def test_a_file_that_is_not_exactly_that_is_refused(world, why, edit):
    with pytest.raises(ValueError):
        cover.parse_cboe(edit(world["texts"]["vix_call"]), "VXTH", ("2006-03-31", 100.0), 4000)


# ---------------------------------------------------------------- 2. the arithmetic
def test_the_cover_is_the_index_less_the_base(world):
    st = cover.pair_stats(world["vxth"], world["base"])
    assert st["from"] == "2006-03-31" and st["to"] == "2026-12-11"
    years = {y: (a, b) for y, a, b in st["years"]}
    assert min(years) == 2007 and max(years) == 2025                    # December to December: neither 2006 nor the year in progress
    assert years[2008][1] == pytest.approx(-0.37, abs=1e-9)
    quiet = [a - b for y, (a, b) in years.items() if y not in (2008, 2013, 2020, 2022)]
    assert all(-0.045 < d < -0.02 for d in quiet)                       # 3% a year, compounded against a rising base
    assert st["median_year"] == pytest.approx(np.median([a - b for a, b in years.values()])) and st["median_year"] < 0
    assert st["years_paid"] == 2 and st["years_counted"] == 19 and st["best_year"][0] in (2008, 2020)
    ep = {e["name"][:4]: e for e in st["episodes"]}
    assert ep["2020"]["base"] == pytest.approx(-0.34, abs=1e-6) and ep["2020"]["diff"] > 0.25 and ep["2020"]["index"] > ep["2020"]["base"]
    assert ep["2022"]["diff"] < 0 and ep["2008"]["diff"] > 0
    assert st["covid_in_typical_years"] == pytest.approx(ep["2020"]["diff"] / -st["median_year"])
    assert st["maxdd"]["index"] < st["maxdd"]["base"]                   # the cover paid in the deepest fall
    # a fall the record does not span is left out, not filled in
    late = cover.pair_stats(world["vxth"].loc["2010-01-04":], world["base"])
    assert not any(e["name"].startswith("2008") for e in late["episodes"])


def test_the_block_sets_traded_beside_the_model_and_counts_where_they_agree(world):
    model = {"vix_call": {"sleeve": {"median_year": -0.008, "episodes": [{"name": "2008: Lehman to the November low", "sleeve": 0.015}, {"name": "2020: COVID", "sleeve": 0.034},
                                                                        {"name": "2022: the whole year", "sleeve": 0.002}]}},
             "put": {"sleeve": {"median_year": -0.0076, "episodes": [{"name": "2020: COVID", "sleeve": 0.015}, {"name": "2022: the whole year", "sleeve": 0.0001}]}}}
    t = cover.traded(model, texts=world["texts"], base=(world["base"], "a test series"), today=pd.Timestamp("2026-12-13"))
    assert t["base"] == "a test series" and t["base_2008"] == pytest.approx(-0.37, abs=1e-9) and t["base_2013"] == pytest.approx(0.324, abs=1e-9) and "traded options" in t["source"]
    c, p = t["vix_call"], t["put"]
    assert c["index"] == "VXTH" and p["index"] == "PPUT" and c["stale_days"] == 2 and p["from"] == "2004-12-31"
    assert c["model_covid_in_typical_years"] == pytest.approx(0.034 / 0.008)
    assert c["agreement"] == {"falls": 3, "same_direction": 2, "differ": ["2022: the whole year"]}       # the model said 2022 paid; the traded index says it cost
    assert p["agreement"] == {"falls": 2, "same_direction": 2, "differ": []}
    json.dumps(t)


def test_a_base_that_is_not_the_sp500_with_dividends_publishes_nothing(world):
    price_only = world["base"] * (1 - 0.00008) ** np.arange(len(world["base"]))       # 2% a year of dividends left out
    with pytest.raises(ValueError, match="2008 return"):
        cover.traded(texts=world["texts"], base=(price_only, "a price index"))
    with pytest.raises(ValueError, match="2008 return"):
        cover.traded(texts=world["texts"], base=(world["base"].loc["2012-01-03":], "too short"))
    off13 = world["base"].copy()
    off13.loc["2013-12-31":] *= 0.975                                    # right in 2008, 2.5 points light in 2013
    with pytest.raises(ValueError, match="2013 return"):
        cover.traded(texts=world["texts"], base=(off13, "half right"))
    flat = pd.Series(100.0 + np.arange(len(world["vxth"])) * 1e-3, index=world["vxth"].index)
    with pytest.raises(ValueError, match="correlation"):
        cover.traded(texts={**world["texts"], "vix_call": _csv("VXTH", flat)}, base=(world["base"], "ok"))


def test_the_base_comes_from_the_first_source_that_answers(monkeypatch, world):
    from buildout import datahub
    asked = []
    frame = pd.DataFrame({"close": world["base"]})

    def yahoo(t, years=10):
        asked.append(t)
        if t.startswith("%5E"):
            raise RuntimeError("HTTP 429")
        return frame
    monkeypatch.setattr(datahub, "yahoo", yahoo)
    monkeypatch.setattr(datahub, "stooq", lambda t: (_ for _ in ()).throw(AssertionError("not reached")))
    lv, src = cover.sp500_total_return()
    assert asked == ["%5ESP500TR", "SPY"] and src == "SPY with dividends (Yahoo)" and len(lv) == len(world["base"])
    monkeypatch.setattr(datahub, "yahoo", lambda t, years=10: frame.iloc[:50])
    monkeypatch.setattr(datahub, "stooq", lambda t: (_ for _ in ()).throw(RuntimeError("down")))
    with pytest.raises(RuntimeError, match="no S&P 500 total return series"):
        cover.sp500_total_return()


# ---------------------------------------------------------------- 3. inside the published block
def _model_world():
    sys.path.insert(0, str(Path(__file__).parent))
    import test_v56 as t56
    idx = t56._days()
    r = t56._index(idx)
    return {"rule": 0.5 * r}, r, t56._vxf(t56._spike(idx)), t56._spike(idx, base=15.0, top=60.0, peak="2020-03-23")


def test_a_failure_in_the_traded_block_costs_only_that_block(world):
    rec, r, vxf, vix = _model_world()
    off = cover.build(rec, r, vxf, vix, traded_data=False)
    assert "traded" not in off and "traded_error" not in off and off["vix_call"]["sleeve"]["purchases"] > 60
    ok = cover.build(rec, r, vxf, vix, traded_data={"texts": world["texts"], "base": (world["base"], "a test series")})
    assert ok["traded"]["vix_call"]["agreement"]["falls"] >= 1 and "traded_error" not in ok
    bad = cover.build(rec, r, vxf, vix, traded_data={"texts": {**world["texts"], "put": "<html>"}, "base": (world["base"], "a test series")})
    assert "traded" not in bad and bad["traded_error"].startswith("ValueError: PPUT: the file's first line") and bad["put"]["sleeve"]["purchases"] > 60
    doc = cover.__doc__
    assert "TRADED PRICES" in doc and "They are not" in doc and "this sleeve" in doc


def test_the_memo_says_what_traded_prices_show(world):
    from buildout import book as bk
    spec = importlib.util.spec_from_file_location("memo_v57", ROOT / "scripts" / "memo.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    rec, r, vxf, vix = _model_world()
    B, T, row = m.load()
    T = json.loads(json.dumps(T))
    T["cover"] = json.loads(json.dumps(bk._clean(cover.build(rec, r, vxf, vix, traded_data=False))))
    assert "until it is tested on traded prices" in m.render(B, T, row)
    T["cover"] = json.loads(json.dumps(bk._clean(cover.build(rec, r, vxf, vix, traded_data={"texts": world["texts"], "base": (world["base"], "a test series")}))))
    text = m.render(B, T, row)
    tc = T["cover"]["traded"]["vix_call"]
    assert "In traded prices (Cboe's VXTH and PPUT indices less the S&P 500, a one-month form of the same idea with a larger budget)" in text
    assert f"a typical year cost {-tc['median_year'] * 100:.1f} points of return for the calls" in text
    assert "The sleeve's own prices are still modelled, so it stays out of the sized call." in text and "until it is tested on traded prices" not in text
    assert len(text.splitlines()) < 160


# ---------------------------------------------------------------- 4. in a browser
@pytest.fixture(scope="module")
def built(tmp_path_factory, world):
    pytest.importorskip("playwright.sync_api")
    from buildout import book as bk
    rec, r, vxf, vix = _model_world()
    out = tmp_path_factory.mktemp("v57") / "site"
    subprocess.run([sys.executable, str(ROOT / "scripts" / "build_site.py"), str(ROOT / "site"), str(out)], check=True, capture_output=True, timeout=300)
    T = json.loads((out / "data" / "track.json").read_text())
    full = json.loads(json.dumps(bk._clean(cover.build(rec, r, vxf, vix, traded_data={"texts": world["texts"], "base": (world["base"], "a test series")}))))
    variants = {"full": full, "none": {k: v for k, v in full.items() if k != "traded"},
                "error": {**{k: v for k, v in full.items() if k != "traded"}, "traded_error": "ValueError: PPUT: the file's first line is '<html>'"},
                "half": {**full, "traded": {k: v for k, v in full["traded"].items() if k != "put"}},
                "bent": {**full, "traded": {**full["traded"], "vix_call": {**full["traded"]["vix_call"], "episodes": "later", "maxdd": None}}}}
    for name, c in variants.items():
        (out / "data" / f"track_{name}.json").write_text(json.dumps({**T, "cover": c}))

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a, **k):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(out)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}", out, full
    srv.shutdown()
    shutil.rmtree(out, ignore_errors=True)


def _look(base, out, name, width=1280):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": width, "height": 900})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        body = (out / "data" / f"track_{name}.json").read_text()
        pg.route("**/data/track.json", lambda route, request: route.fulfill(status=200, content_type="application/json", body=body))
        pg.goto(f"{base}/index.html#book")
        pg.wait_for_selector("#bk-order-s", state="attached", timeout=20000)
        pg.wait_for_timeout(5000)
        got = pg.evaluate("""() => {
          const vis = (q) => { const e = document.querySelector(q); return !!e && e.offsetParent !== null; }, txt = (q) => (vis(q) ? document.querySelector(q).innerText : null);
          const s = document.querySelector('#bk-order-s');
          return { head: txt('#bk-traded-h'), p: txt('#bk-traded-p'), read: txt('#bk-traded-read'), note: txt('#bk-traded-note'),
                   cols: vis('#bk-traded') ? [...document.querySelectorAll('#bk-traded thead th')].map((t) => t.innerText) : null,
                   rows: vis('#bk-traded') ? [...document.querySelectorAll('#bk-traded tbody tr')].map((r) => r.innerText) : null,
                   two: s.querySelectorAll('.hedge-order li')[1].querySelector(':scope > p').innerText, model: vis('#bk-cover-ep'),
                   wide: document.documentElement.scrollWidth > document.documentElement.clientWidth + 1, bad: /NaN|undefined|\\[object/.test(s.innerText) };
        }""")
        b.close()
    return {**got, "errs": errs}


def test_the_page_sets_the_traded_indices_under_the_model(built):
    base, out, full = built
    g = _look(base, out, "full")
    assert g["errs"] == [] and not g["bad"] and g["model"], g
    assert g["head"] == "The same idea in traded prices" and "Compare the pattern, not the size." in g["p"]
    assert g["cols"] == ["Fall", "Dates", "S&P 500", "VXTH less the S&P 500", "PPUT less the S&P 500"]
    assert len(g["rows"]) >= 3 and any(r.startswith("2020: COVID") and "pts" in r for r in g["rows"])
    t = full["traded"]["vix_call"]
    assert f"paid in {t['years_paid']} of {t['years_counted']} years" in g["read"] and "typical years of cost" in g["read"] and "point the same way in" in g["read"]
    assert "Source: Cboe's index history files, VXTH" in g["note"] and "a test series" in g["note"]
    assert "Cboe's traded indices, below, test the same idea in its one-month form." in g["two"] and "until it is tested on traded prices" not in g["two"]
    phone = _look(base, out, "full", width=400)
    assert phone["errs"] == [] and not phone["wide"]


def test_without_the_traded_block_the_page_draws_none_of_it(built):
    base, out, _ = built
    for name in ("none", "half", "bent"):
        g = _look(base, out, name)
        assert g["errs"] == [] and not g["bad"] and g["model"], (name, g)
        assert g["head"] is None and g["rows"] is None and g["read"] is None and g["note"] is None, name      # never in part
        assert "until it is tested on traded prices" in g["two"]
    e = _look(base, out, "error")
    assert e["errs"] == [] and e["rows"] is None and e["head"] is None
    assert e["note"] == "The comparison with Cboe's traded indices could not be read in today's run, so it is left out and not estimated."


# ---------------------------------------------------------------- 5. the notes
def test_the_release_is_written_down():
    import buildout
    assert buildout.__version__ == "0.57.0"
    assert '["v0.57", "Dec 13, 2026"' in (SRC / "reference.js").read_text() and "Version 0.57:" in (ROOT / "CHANGELOG.md").read_text()
    assert "- v0.57:" in (ROOT / "docs" / "REFERENCE.md").read_text()
