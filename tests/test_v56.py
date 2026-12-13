"""v0.56: the hedge, restated.

The call named two hedges, the Nasdaq-100 short and a bond leg, and tested a third (the VIX) only in a release
snapshot. This version puts them in the order the book relies on them:

1. the Nasdaq-100 short is the hedge in the call, and the only one;
2. crash cover, a fixed premium budget on two-to-four-month VIX calls or Nasdaq-100 puts, is tested every day and
   stays out of the sized call because its option prices are modelled (buildout/cover.py);
3. Treasuries left the call's words: on the book's own days the bond leg removed 3% of the variance and deepened the
   worst loss, and it was never counted in the record. The reading is still logged with every entry.

These tests pin the sleeve's accounting (the budget is the most it can lose), its prices, what the page and the memo
say, and that the ledger still carries the bond reading.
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
DATA = ROOT / "site" / "data"


# ---------------------------------------------------------------- a small world: three VIX contracts a day, an index
def _ym(d: pd.Timestamp, k: int) -> int:
    p = d.to_period("M") + k
    return p.year * 100 + p.month


def _vxf(level: pd.Series) -> pd.DataFrame:
    """The record's shape: the contracts one, two and three months out, all at the same level (a flat curve)."""
    idx = level.index
    return pd.DataFrame({"price": level, "m_price": [_ym(d, 2) for d in idx], "carry": level, "m_carry": [_ym(d, 1) for d in idx],
                         "forward": level, "m_forward": [_ym(d, 3) for d in idx]}, index=idx)


def _days(a="2016-01-04", b="2021-12-31") -> pd.DatetimeIndex:
    return pd.bdate_range(a, b)


def _spike(idx, base=18.0, top=45.0, start="2020-02-20", peak="2020-03-18", end="2020-06-30") -> pd.Series:
    s = pd.Series(base, index=idx)
    up = (idx >= start) & (idx <= peak)
    s[up] = np.linspace(base, top, up.sum())
    down = (idx > peak) & (idx <= end)
    s[down] = np.linspace(top, base, down.sum())
    return s


def _index(idx, fall=-0.30, start="2020-02-20", low="2020-03-23") -> pd.Series:
    r = pd.Series(0.0004, index=idx)
    w = (idx > start) & (idx <= low)
    r[w] = (1 + fall) ** (1 / w.sum()) - 1
    return r


# ---------------------------------------------------------------- 1. dates and prices
def test_a_vix_future_settles_thirty_days_before_the_next_months_third_friday():
    assert cover.vix_expiry(202003) == pd.Timestamp("2020-03-18")
    assert cover.vix_expiry(202004) == pd.Timestamp("2020-04-15")
    assert cover.vix_expiry(202401) == pd.Timestamp("2024-01-17")
    assert cover.vix_expiry(202312) == pd.Timestamp("2023-12-20")        # December looks into the next year
    assert all(cover.vix_expiry(m).day_of_week == 2 for m in (201902, 202007, 202211, 202405))


def test_the_option_prices_behave_like_option_prices():
    assert float(cover.black76_call(30, 25, 0, 0.9)) == 5.0 and float(cover.black76_call(20, 25, 0, 0.9)) == 0.0
    assert float(cover.bs_put(70, 80, 0, 0.3)) == 10.0 and float(cover.bs_put(90, 80, 0, 0.3)) == 0.0
    c = [float(cover.black76_call(17, 25.5, 1 / 3, v)) for v in (0.7, 0.9, 1.1)]
    assert 0 < c[0] < c[1] < c[2] < 17                                   # dearer at a higher volatility, never worth more than the future
    assert 0.9 < c[1] < 1.7                                              # about 8% of the future: a far call that is not free
    p = [float(cover.bs_put(1.0, 0.8, 122 / 365, cover.put_vol(v, 1.0, 0.8, 0.45))) for v in (12, 20, 35)]
    assert 0 < p[0] < p[1] < p[2] < 0.8
    assert float(cover.put_vol(20, 1.0, 0.8, 0.45)) == pytest.approx(0.20 * 1.25 + 0.45 * 0.2)
    assert float(cover.put_vol(20, 0.7, 0.8, 0.45)) == pytest.approx(0.25)   # in the money: no skew added
    # deep in the money each is worth its intrinsic value plus a little, deep out of it nearly nothing
    assert float(cover.black76_call(60, 25, 0.25, 0.9)) == pytest.approx(35, abs=0.6) and float(cover.black76_call(8, 25, 0.25, 0.9)) < 0.05
    assert float(cover.bs_put(0.5, 0.8, 0.25, 0.4)) == pytest.approx(0.30, abs=0.01) and float(cover.bs_put(1.4, 0.8, 0.25, 0.3)) < 1e-3


def test_each_contract_is_followed_on_its_own_price_through_the_roll():
    idx = _days("2019-01-02", "2019-06-28")
    f = _vxf(pd.Series(np.linspace(15, 21, len(idx)), index=idx))
    f["forward"] = f["price"] + 2.0                                       # the far contract trades above the near ones
    f["carry"] = f["price"] - 1.0
    wide = cover.contracts(f)
    c = 201904                                                            # forward in January, held in February, carry in March
    assert wide[c].loc["2019-01-15"] == pytest.approx(f["forward"].loc["2019-01-15"])
    assert wide[c].loc["2019-02-15"] == pytest.approx(f["price"].loc["2019-02-15"])
    assert wide[c].loc["2019-03-15"] == pytest.approx(f["carry"].loc["2019-03-15"])
    assert wide[c].loc["2019-05-01":].isna().all()                        # the record stops following it; nothing is invented


# ---------------------------------------------------------------- 2. the budget is the most the sleeve can lose
def test_in_a_quiet_market_the_sleeve_loses_its_budget_and_no_more():
    idx = _days()
    for budget in (0.005, 0.01, 0.02):
        s = cover.vix_call_sleeve(_vxf(pd.Series(18.0, index=idx)), budget=budget)
        spent = budget / 12 * len(s["purchases"])
        assert s["skipped"] <= 1 and len(s["purchases"]) >= 71        # the last month-end has no day after it to mark
        assert -spent - 1e-12 <= s["pnl"].sum() < -0.6 * spent            # most of every premium decays; never more than was paid
        yearly = s["pnl"].groupby(s["pnl"].index.year).sum()
        assert (yearly.iloc[1:-1] > -budget * 1.02).all() and (yearly.iloc[1:-1] < 0).all()
        assert all(p["multiple"] < 1 for p in s["purchases"] if p["sold"])
    p = cover.put_sleeve((1 + _index(idx, fall=0.0)).cumprod(), pd.Series(15.0, index=idx), budget=0.01)
    spent = 0.01 / 12 * len(p["purchases"])
    assert -spent - 1e-12 <= p["pnl"].sum() < -0.6 * spent


def test_a_fast_spike_pays_many_times_the_premium_and_a_slow_one_does_not():
    idx = _days()
    quiet = cover.vix_call_sleeve(_vxf(pd.Series(18.0, index=idx)))["pnl"]
    fast = cover.vix_call_sleeve(_vxf(_spike(idx)))
    won = fast["pnl"].loc["2020-02-20":"2020-03-18"].sum()
    assert won > 0.01 and won > 10 * abs(quiet.loc["2020-02-20":"2020-03-18"].sum())      # more than a year's budget in a month
    assert max(p["peak_multiple"] for p in fast["purchases"]) > 5
    # the same rise spread over two years: every purchase is struck 50% above a future that never gets there in time
    slow = cover.vix_call_sleeve(_vxf(pd.Series(np.linspace(18, 45, len(idx)), index=idx)))
    assert slow["pnl"].sum() < 0 and max(p["peak_multiple"] for p in slow["purchases"]) < 3
    # the puts: a 30% fall in a month pays, the same fall spread over the whole record does not
    lv = (1 + _index(idx)).cumprod()
    vx = _spike(idx, base=15.0, top=60.0, peak="2020-03-23")
    hit = cover.put_sleeve(lv, vx)["pnl"].loc["2020-02-20":"2020-03-23"].sum()
    assert hit > 0.005
    grind = (1 + pd.Series((0.7) ** (1 / len(idx)) - 1, index=idx)).cumprod()
    assert cover.put_sleeve(grind, pd.Series(22.0, index=idx))["pnl"].sum() < 0


def test_a_dearer_assumption_buys_less_cover():
    idx = _days()
    f = _vxf(_spike(idx))
    wins = [cover.vix_call_sleeve(f, vov=v)["pnl"].loc["2020-02-20":"2020-03-18"].sum() for v in cover.VOVS]
    assert wins[0] > wins[1] > wins[2] > 0
    lv, vx = (1 + _index(idx)).cumprod(), _spike(idx, base=15.0, top=60.0, peak="2020-03-23")
    hits = [cover.put_sleeve(lv, vx, skew=k)["pnl"].loc["2020-02-20":"2020-03-23"].sum() for k in cover.SKEWS]
    assert hits[0] > hits[1] > hits[2] > 0


def test_half_the_spread_is_paid_each_way():
    idx = _days("2019-01-02", "2019-12-31")
    f = _vxf(pd.Series(18.0, index=idx))
    free = cover.vix_call_sleeve(f, spread=0.0)
    paid = cover.vix_call_sleeve(f, spread=0.10)
    t = pd.Timestamp(paid["purchases"][0]["bought"])
    assert free["pnl"].at[t] == pytest.approx(0.0, abs=1e-12)
    assert paid["pnl"].at[t] == pytest.approx(-(0.01 / 12) * (1 - 1 / 1.05))
    assert paid["pnl"].sum() < free["pnl"].sum()


# ---------------------------------------------------------------- 3. the published block
@pytest.fixture(scope="module")
def block():
    idx = _days()
    r = _index(idx)
    rule = 0.5 * r + pd.Series(np.random.default_rng(56).normal(0, 0.002, len(idx)), index=idx)
    return cover.build({"rule": rule, "hold": 2.0 * rule}, r, _vxf(_spike(idx)), _spike(idx, base=15.0, top=60.0, peak="2020-03-23"),
                       traded_data=False)                               # v0.57: the traded block needs the network; test_v57 covers it


def test_the_block_says_what_it_is_and_what_the_budget_bought(block):
    from buildout import book as bk
    o = json.loads(json.dumps(bk._clean(block)))                         # it survives the trip to the page
    assert o["priced"] == "modelled" and o["budget"] == 0.01 and o["budgets"] == [0.005, 0.01, 0.02] and o["spread"] == 0.10
    assert o["assumptions"]["vovs"] == [0.7, 0.9, 1.1] and o["assumptions"]["skews"] == [0.3, 0.45, 0.6]
    for k in ("vix_call", "put"):
        s = o[k]["sleeve"]
        assert 0.5 < s["lost_most"] <= 1 and s["median_year"] < 0 and s["best_multiple"] > 3
        ep = {e["name"]: e for e in s["episodes"]}
        assert ep["2020: COVID"]["sleeve"] > 0 and ep["2020: COVID"]["index"] == pytest.approx(-0.30, abs=0.02)
        assert ep["2020: COVID"]["vix_high"] > ep["2020: COVID"]["vix_start"]
        rows = o[k]["book"]["rows"]
        assert [(r["record"], r["budget"]) for r in rows] == [(n, b) for n in ("rule", "hold") for b in (0.0, 0.005, 0.01, 0.02)]
        base, one = rows[0], rows[2]
        assert one["y2020"] > base["y2020"] and one["cagr_cost"] == pytest.approx(base["cagr"] - one["cagr"])
        assert len(o[k]["sensitivity"]) == 3
    n = o["now"]
    assert n["monthly_per_million"] == pytest.approx(833.33, abs=0.01) and len(n["put"]) == 3
    assert n["put"][0]["notional_covered"] > n["put"][1]["notional_covered"] > n["put"][2]["notional_covered"] > 0


def test_the_record_step_runs_the_sleeve_and_a_failure_there_never_blocks_the_record():
    t = (ROOT / "buildout" / "track.py").read_text()
    assert 'out["cover"] = cover.build({"rule": pp["call"][1], "hold": pp["hold"][1]}, P["E"]["QQQ"])' in t
    assert 'out["cover_error"] = f"{type(exc).__name__}: {exc}"[:200]' in t
    doc = cover.__doc__
    assert "MODELLED, not traded" in doc and "stays out of the sized call" in doc


# ---------------------------------------------------------------- 4. the call's words and the ledger
def test_a_new_entry_still_logs_the_bond_reading_and_says_it_is_not_in_the_call():
    from buildout import ledger
    book = {"size": 0.45, "binding": "drawdown_cap", "frontier": [{"gross": 0.45, "short": 0.0, "meets": True}, {"gross": 1.0, "short": 1.0, "meets": True}],
            "correlation": {"state": "hedging"}, "hedges": {"now": {"bond_ratio": 0.39}}, "asof": "2026-12-11"}
    c = ledger.make_entry(book, "0.56.0", None, ts="2026-12-12T12:00:00Z")["call"]
    assert c["bond_hedge"] == "on" and c["bond_state"] == "hedging" and c["bond_ratio"] == 0.39 and c["bond_in_call"] is False
    assert c["menu_high"] == {"gross": 1.0, "short": 1.0}


def test_the_calls_words_carry_the_index_short_and_nothing_else():
    book, td, dec = (SRC / "book.js").read_text(), (SRC / "trackdesk.js").read_text(), (SRC / "decide.js").read_text()
    assert "Bond hedge on" not in book and "No bond hedge" not in book and "No bond hedge" not in td
    assert "The Nasdaq-100 short is the call's only hedge." in td and "Bonds are in as a hedge" not in td
    assert "The index short is the only hedge in the call." in dec
    assert "function renderHedgeOrder()" in book and '"bk-order-t"' in (SRC / "boot.js").read_text()
    assert '"daily_rule", "cover"].forEach' in (SRC / "boot.js").read_text()


def _memo():
    spec = importlib.util.spec_from_file_location("memo_v56", ROOT / "scripts" / "memo.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_the_memo_gives_the_hedge_order_from_the_days_files(block):
    from buildout import book as bk
    m = _memo()
    B, T, row = m.load()
    T = json.loads(json.dumps(T))
    T.pop("cover", None)
    text = m.render(B, T, row)
    assert "## Hedges, in order" in text and "Bond hedge on:" not in text
    assert "1. **The Nasdaq-100 short is the hedge in the call.**" in text and "The index short is the call's only hedge." in text
    assert "2. **Crash cover is insurance, and is not in the call.**" in text and "is not in the day's files yet" in text
    assert "3. **Treasuries are a tested method that left the call.**" in text and "never counted in the record" in text
    P = B["hedges"]["policies"]
    assert f"cut its volatility from {m.pct(P['none']['vol'])} to {m.pct(P['nasdaq_beta']['vol'])} and held the worst loss to {m.pct(P['nasdaq_beta']['max_drawdown'])}" in text
    assert f"the worst loss was {m.pct(P['bond_when_it_hedges']['max_drawdown'])} against {m.pct(P['none']['max_drawdown'])} unhedged" in text
    T["cover"] = json.loads(json.dumps(bk._clean(block)))
    with_cover = m.render(B, T, row)
    cs = T["cover"]["vix_call"]["sleeve"]
    assert f"In the model a typical year costs {m.pct(-cs['median_year'], 1)} of NAV." in with_cover and "is not in the day's files yet" not in with_cover
    assert "stays out of the sized call until it is tested on traded prices" in with_cover
    assert "**Crash cover enters the call** if a test on traded option prices confirms what the model shows." in with_cover
    assert len(with_cover.splitlines()) < 160


# ---------------------------------------------------------------- 5. in a browser
@pytest.fixture(scope="module")
def built(tmp_path_factory, block):
    pytest.importorskip("playwright.sync_api")
    from buildout import book as bk
    out = tmp_path_factory.mktemp("v56") / "site"
    subprocess.run([sys.executable, str(ROOT / "scripts" / "build_site.py"), str(ROOT / "site"), str(out)], check=True, capture_output=True, timeout=300)
    plain = json.loads((out / "data" / "track.json").read_text())
    plain.pop("cover", None)
    (out / "data" / "track_plain.json").write_text(json.dumps(plain))
    plain["cover"] = json.loads(json.dumps(bk._clean(block)))
    (out / "data" / "track_cover.json").write_text(json.dumps(plain))

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a, **k):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(out)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}", out
    srv.shutdown()
    shutil.rmtree(out, ignore_errors=True)


def _look(base, out, track, page="index.html", width=1280, block_all=False):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": width, "height": 900})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        if block_all:
            pg.route("**/data/**", lambda route, request: route.abort())
        else:
            body = (out / "data" / track).read_text()
            pg.route("**/data/track.json", lambda route, request: route.fulfill(status=200, content_type="application/json", body=body))
        pg.goto(f"{base}/{page}")
        pg.wait_for_selector("#hm-call", state="attached", timeout=20000)
        pg.wait_for_timeout(4000)
        home = pg.evaluate("() => ({ call: document.querySelector('#hm-call').innerText, why: document.querySelector('#hm-why').innerText })")
        pg.goto(f"{base}/{page}#book")
        pg.wait_for_selector("#bk-order-s", state="attached", timeout=20000)
        pg.wait_for_timeout(2500)
        got = pg.evaluate("""() => {
          const s = document.querySelector('#bk-order-s'), vis = (q) => { const e = document.querySelector(q); return !!e && e.offsetParent !== null; };
          return { shown: s.offsetParent !== null, items: [...s.querySelectorAll('.hedge-order li')].map((li) => ({ name: li.querySelector('h3').innerText, role: li.querySelector('.role').innerText, text: li.querySelector(':scope > p').innerText, inCall: li.classList.contains('in-call') })),
                   episodes: vis('#bk-cover-ep') ? [...document.querySelectorAll('#bk-cover-ep tbody tr')].map((r) => r.innerText) : null,
                   book: vis('#bk-cover-book') ? [...document.querySelectorAll('#bk-cover-book tbody tr')].map((r) => r.innerText) : null,
                   note: vis('#bk-cover-note') ? document.querySelector('#bk-cover-note').innerText : null,
                   after: s.previousElementSibling.getAttribute('aria-labelledby'), wide: document.documentElement.scrollWidth > document.documentElement.clientWidth + 1,
                   bad: /NaN|undefined|\\[object/.test(s.innerText) };
        }""")
        b.close()
    return {**got, "home": home, "errs": errs}


def test_the_page_states_the_hedge_order_with_the_days_numbers(built):
    base, out = built
    g = _look(base, out, "track_cover.json")
    assert g["errs"] == [] and g["shown"] and not g["bad"] and g["after"] == "bk-front-t", g
    assert [i["name"] for i in g["items"]] == ["1. Nasdaq-100 short", "2. Crash cover", "3. Treasuries"]
    assert [i["role"] for i in g["items"]] == ["In the call", "Insurance, not in the call", "Tested, left the call"]
    assert [i["inCall"] for i in g["items"]] == [True, False, False]
    assert "cut its volatility from" in g["items"][0]["text"] and "specific to these nine stocks" in g["items"][0]["text"]
    assert "variance" not in " ".join(i["text"] for i in g["items"])     # the summary's plain-words rule (test_v49) holds here too
    assert "In the model a typical year costs" in g["items"][1]["text"] and "stays out of the sized call until it is tested on traded prices" in g["items"][1]["text"]
    assert "never counted in the record" in g["items"][2]["text"] and "still logged every day" in g["items"][2]["text"]
    assert g["episodes"] and any(r.startswith("2020: COVID") for r in g["episodes"])
    assert g["book"] and len(g["book"]) == 8 and g["book"][0].startswith("No cover (")
    assert "No listed option price enters these figures." in g["note"] and "a month for each $1m of NAV" in g["note"]
    assert "computed by the daily run" not in g["note"]
    assert "Bond" not in g["home"]["call"] and "bond" not in g["home"]["why"].lower()
    assert g["home"]["why"].endswith("The Nasdaq-100 short is the call's only hedge.")


def test_a_file_without_the_sleeve_says_so_and_draws_no_table(built):
    base, out = built
    g = _look(base, out, "track_plain.json")
    assert g["errs"] == [] and g["shown"] and not g["bad"] and len(g["items"]) == 3
    assert "is not in this copy of the page" in g["items"][1]["text"] and g["episodes"] is None and g["book"] is None and g["note"] is None
    for name, edit in (("no sleeves", lambda c: c.pop("put")), ("a list for a sleeve", lambda c: c.__setitem__("vix_call", [1, 2])),
                       ("episodes not a list", lambda c: c["put"]["sleeve"].__setitem__("episodes", "soon")), ("no assumptions", lambda c: c.pop("assumptions"))):
        t = json.loads((out / "data" / "track_cover.json").read_text())
        edit(t["cover"])
        (out / "data" / "track_bad.json").write_text(json.dumps(t))
        bad = _look(base, out, "track_bad.json")
        assert bad["errs"] == [] and len(bad["items"]) == 3 and not bad["bad"], (name, bad)
        assert (bad["episodes"] is None) == (name != "no assumptions"), name      # a block it cannot read is absent, never drawn in part
    snap = _look(base, out, "track_plain.json", block_all=True)          # the built-in snapshot: the same three rows, no errors
    assert snap["errs"] == [] and len(snap["items"]) == 3 and snap["episodes"] is None and not snap["bad"]


def test_the_section_fits_a_phone_and_the_library_carries_it_too(built):
    base, out = built
    phone = _look(base, out, "track_cover.json", width=400)
    assert phone["errs"] == [] and phone["shown"] and not phone["wide"], phone
    lib = _look(base, out, "track_cover.json", page="library.html")
    assert lib["errs"] == [] and len(lib["items"]) == 3 and "Bond hedge" not in lib["home"]["call"]


# ---------------------------------------------------------------- 6. the notes
def test_the_release_is_written_down():
    import buildout
    assert buildout.__version__ >= "0.56.0"
    assert '["v0.56", "Dec 13, 2026"' in (SRC / "reference.js").read_text() and "Version 0.56:" in (ROOT / "CHANGELOG.md").read_text()
    assert "- v0.56:" in (ROOT / "docs" / "REFERENCE.md").read_text()
    fails = (SRC / "memos.js").read_text()
    assert '{ d: "2026-12-13", v: "v0.56"' in fails and "never counted in the record" in fails
