"""Crash cover (v0.56): a fixed premium budget spent on convex options, tested beside the book.

The hedge order this version adopts has three tiers:

  1. the Nasdaq-100 short, sized by the rule, is the hedge in the call (book.py, track.py);
  2. crash cover is insurance on top: a fixed share of NAV a year spent on options that pay many times their
     cost in a fast fall and expire worthless otherwise;
  3. Treasuries are a tested method that the call no longer carries (the bond leg cut 3% of this book's variance
     and deepened its worst loss; the reading is still published every day).

This module is tier 2. Two instruments, each bought once a month and held two months, so two purchases are always
open and the options held are two to four months from expiry:

  vix_call   calls on the VIX future about four months out, struck 50% above that future, sold at about two months.
             The futures are real: pysystemtrade's record of the three contracts it follows, Feb 2006 to Mar 2024.
  put        puts on the Nasdaq-100 (QQQ's level), struck 20% below it, four months to expiry, sold at two months.
             The index and the VIX are real, to the latest close.

The OPTION PRICES ARE MODELLED, not traded: Black-76 on the VIX future at an assumed volatility `vov` (the first
draft priced the call off the future's own realized volatility, which in a calm year made a far-out call nearly free
and the March 2020 payoff 500 times its cost; listed VIX calls are never that cheap, so the volatility is now an
assumed level, as in vixhedge.py); Black-Scholes on the index at the VIX times 1.25 (the Nasdaq-100 runs hotter than
the S&P 500) plus `skew` for as far as the put is out of the money. Each is reported at three values of its
assumption, and a 10% round trip is charged on premium. No listed option quote enters this file, so nothing here is a
traded result, and the sleeve stays out of the sized call until it is tested on traded prices.

The budget is the design, in Taleb's and Spitznagel's sense: the premium is the most the sleeve can lose in a year,
it is spent whether or not the market looks calm, and the question the tables answer is what that fixed loss buys.
"""
from __future__ import annotations

import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CARVER_VIX = "https://raw.githubusercontent.com/robcarver17/pysystemtrade/master/data/futures/multiple_prices_csv/VIX.csv"
VIX_DAILY = "https://raw.githubusercontent.com/datasets/finance-vix/main/data/vix-daily.csv"

BUDGET = 0.01                       # share of NAV a year spent on premium: the sleeve's whole risk
BUDGETS = (0.005, 0.01, 0.02)
HOLD_MONTHS = 2                     # bought about four months out, sold about two months out
VIX_STRIKE = 1.5                    # the call's strike over the future at the purchase
PUT_STRIKE = 0.80                   # the put's strike over the index at the purchase
PUT_DAYS = 122                      # calendar days to the put's expiry at the purchase
SPREAD = 0.10                       # round trip on premium for an out-of-the-money option: half in, half out
VOVS = (0.7, 0.9, 1.1)              # assumed volatility of the four-month VIX future for a call this far out of the money
SKEWS = (0.30, 0.45, 0.60)          # volatility added per 100% of moneyness the put is out of the money (0.45 = 9 points at 20% out)
NDX_OVER_VIX = 1.25                 # at-the-money Nasdaq-100 volatility as a multiple of the VIX
BASE = {"vov": 0.9, "skew": 0.45}
EPISODES = [("2008: Lehman to the November low", "2008-09-12", "2008-11-20"), ("2010: the flash crash", "2010-04-23", "2010-07-02"),
            ("2011: the US downgrade", "2011-07-22", "2011-10-03"), ("2015: the August devaluation", "2015-08-17", "2015-08-25"),
            ("2018: Volmageddon", "2018-01-26", "2018-02-08"), ("2018: the fourth quarter", "2018-10-03", "2018-12-24"),
            ("2020: COVID", "2020-02-19", "2020-03-23"), ("2022: the whole year", "2021-12-31", "2022-12-30"),
            ("2025: the tariff week", "2025-04-02", "2025-04-08")]


# ------------------------------------------------------------------ data
def _fetch(url: str, path: Path, max_age_days: float) -> str:
    """A public file, cached; a stale copy is kept if the fetch fails, and the error is the caller's to report."""
    if path.exists() and time.time() - path.stat().st_mtime < max_age_days * 86400:
        return path.read_text()
    from .data import http
    try:
        text = http.get(url, timeout=60).decode()
    except Exception:                                          # noqa: BLE001
        if path.exists():
            return path.read_text()
        raise
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return text


def vix_futures(cache: str | Path | None = None) -> pd.DataFrame:
    from . import futures as fu
    return fu.parse_carver(_fetch(CARVER_VIX, Path(cache or ROOT / ".cache" / "vix") / "VIX.csv", 7))


def vix_index(cache: str | Path | None = None) -> pd.Series:
    import io
    v = pd.read_csv(io.StringIO(_fetch(VIX_DAILY, Path(cache or ROOT / ".cache" / "vix") / "vix-daily.csv", 0.5)))
    v["DATE"] = pd.to_datetime(v["DATE"])
    return v.set_index("DATE")["CLOSE"].astype(float).sort_index()


def vix_expiry(yyyymm: int) -> pd.Timestamp:
    """A VIX future settles on the Wednesday 30 days before the third Friday of the following month."""
    y, m = divmod(int(yyyymm), 100)
    y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    first = pd.Timestamp(year=y, month=m, day=1)
    return first + pd.Timedelta(days=(4 - first.day_of_week) % 7 + 14) - pd.Timedelta(days=30)


def contracts(f: pd.DataFrame) -> pd.DataFrame:
    """One column per contract month, one row per day: each contract's own price wherever the record follows it
    (as the forward, then the held, then the carry contract), so an option on it can be marked on its own future."""
    parts = []
    for px, mm in (("carry", "m_carry"), ("price", "m_price"), ("forward", "m_forward")):
        x = f[[px, mm]].dropna()
        parts.append(pd.DataFrame({"day": x.index, "contract": x[mm].astype(int).to_numpy(), "px": x[px].astype(float).to_numpy()}))
    long = pd.concat(parts).drop_duplicates(["day", "contract"], keep="last")
    return long.pivot(index="day", columns="contract", values="px").sort_index()


def month_ends(idx: pd.DatetimeIndex) -> list[pd.Timestamp]:
    s = pd.Series(idx, index=idx)
    return list(s.groupby(idx.to_period("M")).last())


# ------------------------------------------------------------------ prices (modelled)
def black76_call(F, K, T, s):
    from scipy.stats import norm
    F, K, T, s = (np.asarray(x, float) for x in (F, K, T, s))
    sT = np.maximum(s * np.sqrt(np.maximum(T, 1e-9)), 1e-9)
    d1 = (np.log(np.maximum(F, 1e-12) / K) + 0.5 * sT ** 2) / sT
    return np.where(T > 0, F * norm.cdf(d1) - K * norm.cdf(d1 - sT), np.maximum(F - K, 0.0))


def bs_put(S, K, T, s):
    from scipy.stats import norm
    S, K, T, s = (np.asarray(x, float) for x in (S, K, T, s))
    sT = np.maximum(s * np.sqrt(np.maximum(T, 1e-9)), 1e-9)
    d1 = (np.log(np.maximum(S, 1e-12) / K) + 0.5 * sT ** 2) / sT
    return np.where(T > 0, K * norm.cdf(-(d1 - sT)) - S * norm.cdf(-d1), np.maximum(K - S, 0.0))


def put_vol(vix, S, K, skew: float):
    """The put's volatility: the VIX scaled to the Nasdaq-100, plus the skew for as far as the put is out of the money."""
    return np.asarray(vix, float) / 100 * NDX_OVER_VIX + skew * np.maximum(0.0, 1 - K / np.asarray(S, float))


# ------------------------------------------------------------------ the sleeve
def _book(pnl: pd.Series, purchases: list[dict], skipped: int, budget: float) -> dict:
    return {"pnl": pnl, "purchases": purchases, "skipped": skipped, "budget": budget}


def _run(days: pd.DatetimeIndex, buys: list[pd.Timestamp], open_tranche, budget: float, spread: float, hold: int) -> dict:
    """The accounting both instruments share. `open_tranche(t)` returns (premium at t, value path after t to the
    sale or the last day known) or None when the purchase cannot be priced that month. Per $1 of NAV: a twelfth of
    the budget is paid at each purchase, the position is marked every day, and half the spread is lost each way."""
    pnl = pd.Series(0.0, index=days)
    purchases, skipped = [], 0
    for i, t in enumerate(buys):
        sell = buys[i + hold] if i + hold < len(buys) else None
        got = open_tranche(t, sell if sell is not None else days[-1])
        if got is None:
            skipped += 1
            continue
        prem, val = got
        if not np.isfinite(prem) or prem <= 0 or not len(val):
            skipped += 1
            continue
        outlay = budget / 12
        qty = outlay / (prem * (1 + spread / 2))
        mid = prem * qty
        pnl.at[t] += mid - outlay                               # half the spread, lost on the way in
        v = val * qty
        pnl.loc[v.index] += v.diff().fillna(v.iloc[0] - mid).to_numpy()
        sold = sell is not None and v.index[-1] >= sell
        if sold:
            pnl.at[v.index[-1]] -= v.iloc[-1] * spread / 2      # and on the way out
        got_back = float(v.iloc[-1] * (1 - spread / 2)) if sold else float(v.iloc[-1])
        purchases.append({"bought": str(t.date()), "sold": str(v.index[-1].date()) if sold else None, "multiple": got_back / outlay,
                          "peak_multiple": float(v.max() / outlay)})
    return _book(pnl, purchases, skipped, budget)


def vix_call_sleeve(f: pd.DataFrame, budget: float = BUDGET, vov: float = BASE["vov"], strike: float = VIX_STRIKE,
                    spread: float = SPREAD, hold: int = HOLD_MONTHS) -> dict:
    wide = contracts(f)
    days = f.index
    buys = month_ends(days)

    def open_tranche(t, until):
        c, F0 = f.at[t, "m_forward"], f.at[t, "forward"]
        if not (np.isfinite(c) and np.isfinite(F0)) or F0 <= 0:
            return None
        c = int(c)
        exp = vix_expiry(c)
        T0 = (exp - t).days / 365
        if T0 < 60 / 365 or c not in wide.columns:              # the record sometimes follows a nearer contract: not this month's trade
            return None
        K, s = strike * F0, vov
        prem = float(black76_call(F0, K, T0, s))
        px = wide[c].loc[t:until].ffill().dropna().iloc[1:]
        px = px[px.index < exp]
        if not len(px):
            return None
        T = np.maximum((exp - px.index).days.to_numpy() / 365, 1 / 365)
        return prem, pd.Series(black76_call(px.to_numpy(), K, T, s), index=px.index)

    return _run(days, buys, open_tranche, budget, spread, hold)


def put_sleeve(level: pd.Series, vix: pd.Series, budget: float = BUDGET, skew: float = BASE["skew"], strike: float = PUT_STRIKE,
               spread: float = SPREAD, hold: int = HOLD_MONTHS) -> dict:
    level = level.dropna()
    v = vix.reindex(level.index).ffill()
    ok = v.notna()
    level, v = level[ok], v[ok]
    days = level.index
    buys = month_ends(days)

    def open_tranche(t, until):
        S0 = float(level.at[t])
        K, exp = strike * S0, t + pd.Timedelta(days=PUT_DAYS)
        prem = float(bs_put(S0, K, PUT_DAYS / 365, put_vol(v.at[t], S0, K, skew)))
        px = level.loc[t:until].iloc[1:]
        px = px[px.index < exp]
        if not len(px):
            return None
        T = np.maximum((exp - px.index).days.to_numpy() / 365, 1 / 365)
        return prem / S0, pd.Series(bs_put(px.to_numpy(), K, T, put_vol(v.reindex(px.index).to_numpy(), px.to_numpy(), K, skew)) / S0, index=px.index)

    return _run(days, buys, open_tranche, budget, spread, hold)


# ------------------------------------------------------------------ what it bought
def sleeve_stats(s: dict, index_ret: pd.Series | None = None, vix: pd.Series | None = None) -> dict:
    """The sleeve on its own, per $1 of NAV: each year's result, what a year with no payoff costs, how the purchases
    ended, and each named fall beside the index's move over the same days."""
    pnl = s["pnl"]
    done = [p for p in s["purchases"] if p["sold"]]
    mult = np.array([p["multiple"] for p in done]) if done else np.array([])
    years = pnl.groupby(pnl.index.year).sum()
    full = years.iloc[1:-1] if len(years) > 2 else years       # the first and last calendar years are partial
    out = {"from": str(pnl.index[0].date()), "to": str(pnl.index[-1].date()), "budget": s["budget"],
           "purchases": len(s["purchases"]), "skipped": s["skipped"],
           "lost_most": float((mult < 0.5).mean()) if len(mult) else None, "paid_more_than_cost": float((mult > 1).mean()) if len(mult) else None,
           "median_multiple": float(np.median(mult)) if len(mult) else None, "best_multiple": float(mult.max()) if len(mult) else None,
           "best_bought": done[int(mult.argmax())]["bought"] if len(mult) else None,
           "years": [[int(y), float(v)] for y, v in years.items()],
           "mean_year": float(full.mean()) if len(full) else None, "median_year": float(full.median()) if len(full) else None,
           "years_paid": int((full > 0).sum()), "years_counted": int(len(full)),
           "best_year": [int(full.idxmax()), float(full.max())] if len(full) else None, "episodes": []}
    for name, a, b in EPISODES:
        w = pnl.loc[a:b]
        if len(w) < 3 or pd.Timestamp(a) < pnl.index[0] or pd.Timestamp(b) > pnl.index[-1] + pd.Timedelta(days=5):
            continue
        row = {"name": name, "from": a, "to": b, "sleeve": float(w.iloc[1:].sum())}      # from the close of the first day
        if index_ret is not None:
            x = index_ret.loc[a:b].iloc[1:]
            row["index"] = float((1 + x).prod() - 1) if len(x) > 2 and x.index[0] <= pd.Timestamp(a) + pd.Timedelta(days=7) else None
        if vix is not None:
            vv = vix.loc[a:b]
            if len(vv):
                row["vix_start"], row["vix_high"] = float(vv.iloc[0]), float(vv.max())
        out["episodes"].append(row)
    return out


def _window(x: pd.Series, a: str, b: str):
    w = x.loc[a:b]
    return float((1 + w.iloc[1:]).prod() - 1) if len(w) > 2 else None


def book_metrics(x: pd.Series) -> dict:
    from .vixhedge import _dd, _es21
    return {"cagr": float((1 + x).prod() ** (252 / len(x)) - 1), "vol": float(x.std() * np.sqrt(252)), "maxdd": _dd(x), "es21": _es21(x),
            "y2020": _window(x, "2020-02-19", "2020-03-23"), "y2022": _window(x, "2021-12-31", "2022-12-30"),
            "worst_month": float(((1 + x).resample("ME").prod() - 1).min())}


def on_book(records: dict[str, pd.Series], make_sleeve, budgets=BUDGETS) -> dict:
    """Each record with the sleeve at each budget, over the days the record and the sleeve share. The sleeve's result
    per $1 of NAV is added to the record's daily return: the budget is a share of NAV, reset every month."""
    sleeves = {b: make_sleeve(b)["pnl"] for b in budgets}
    rows, span = [], None
    for name, r in records.items():
        r = r.dropna()
        idx = r.index[(r.index >= sleeves[budgets[0]].index[0]) & (r.index <= sleeves[budgets[0]].index[-1])]
        if len(idx) < 252:
            continue
        span = (str(idx[0].date()), str(idx[-1].date()))
        base = book_metrics(r.reindex(idx))
        rows.append({"record": name, "budget": 0.0, **base})
        for b in budgets:
            m = book_metrics(r.reindex(idx) + sleeves[b].reindex(idx).fillna(0.0))
            rows.append({"record": name, "budget": b, **m, "cagr_cost": base["cagr"] - m["cagr"], "maxdd_cut": base["maxdd"] - m["maxdd"],
                         "es_cut": base["es21"] - m["es21"]})
    return {"from": span[0] if span else None, "to": span[1] if span else None, "rows": rows}


def _sensitivity(make, values, key: str, index_ret) -> list[dict]:
    out = []
    for v in values:
        st = sleeve_stats(make(v), index_ret)
        covid = next((e["sleeve"] for e in st["episodes"] if e["name"].startswith("2020")), None)
        out.append({key: v, "median_year": st["median_year"], "mean_year": st["mean_year"], "best_multiple": st["best_multiple"],
                    "lost_most": st["lost_most"], "covid": covid})
    return out


def now(level: pd.Series, vix: pd.Series, budget: float = BUDGET) -> dict:
    """What the budget buys at the latest close, in the model's prices: the put's premium, and the notional the two
    open purchases cover. No listed quote enters this: it is a size to expect, not an order."""
    S, v = float(level.dropna().iloc[-1]), float(vix.dropna().iloc[-1])
    rows = []
    for skew in SKEWS:
        prem = float(bs_put(1.0, PUT_STRIKE, PUT_DAYS / 365, put_vol(v, 1.0, PUT_STRIKE, skew))) * (1 + SPREAD / 2)
        rows.append({"skew": skew, "premium": prem, "notional_covered": HOLD_MONTHS * (budget / 12) / prem})
    return {"date": str(vix.dropna().index[-1].date()), "vix": v, "vix_pct_since_1990": float((vix < v).mean()), "budget": budget,
            "monthly_per_million": budget / 12 * 1e6, "put": rows}


def build(records: dict[str, pd.Series], qqq_ret: pd.Series, vxf: pd.DataFrame | None = None, vix: pd.Series | None = None) -> dict:
    """records: daily returns by name (the rule's record, the book held in full). qqq_ret: QQQ's daily total return."""
    vxf = vxf if vxf is not None else vix_futures()
    vix = vix if vix is not None else vix_index()
    q = qqq_ret.dropna()
    level = (1 + q).cumprod()
    out = {"schema": 1, "priced": "modelled", "budget": BUDGET, "budgets": list(BUDGETS), "spread": SPREAD, "hold_months": HOLD_MONTHS,
           "assumptions": {"vix_strike": VIX_STRIKE, "put_strike": PUT_STRIKE, "put_days": PUT_DAYS, "vovs": list(VOVS), "skews": list(SKEWS),
                           "base": BASE, "ndx_over_vix": NDX_OVER_VIX},
           "sources": {"vix_futures": "pysystemtrade (R. Carver), multiple_prices_csv/VIX.csv", "vix": "Cboe VIX daily close (datasets/finance-vix)",
                       "index": "QQQ total return, the book's price files"}}
    out["vix_call"] = {"label": "VIX calls, two to four months, struck 50% over the future",
                       "sleeve": sleeve_stats(vix_call_sleeve(vxf), q, vix),
                       "book": on_book(records, lambda b: vix_call_sleeve(vxf, budget=b)),
                       "sensitivity": _sensitivity(lambda m: vix_call_sleeve(vxf, vov=m), VOVS, "vov", q)}
    out["put"] = {"label": "Nasdaq-100 puts, two to four months, struck 20% under the index",
                  "sleeve": sleeve_stats(put_sleeve(level, vix), q, vix),
                  "book": on_book(records, lambda b: put_sleeve(level, vix, budget=b)),
                  "sensitivity": _sensitivity(lambda s: put_sleeve(level, vix, skew=s), SKEWS, "skew", q)}
    out["now"] = now(level, vix)
    return out
