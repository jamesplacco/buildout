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

TRADED PRICES (v0.57). Cboe publishes two indices that hold the S&P 500 with this kind of cover and are priced from
the options that traded: VXTH buys one-month VIX calls each month (bought at the ask), PPUT buys a one-month put
struck 5% under the index. Each index less the S&P 500's total return is what the cover added. `traded()` reads
both files in the daily run and sets them beside the model: the cost of a typical year, each named fall, and how
many typical years of cost the 2020 crash paid back, which does not depend on the size of the budget. They are not
this sleeve (one-month options, larger budgets, the S&P 500 and not the Nasdaq-100): they test the idea and the
model's pattern, not this sleeve's exact numbers.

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
            ("2024: the August unwind", "2024-07-10", "2024-08-07"),      # v0.60: the Nasdaq-100 fund's closing high to its closing low
            ("2025: the tariff week", "2025-04-02", "2025-04-08")]


# ------------------------------------------------------------------ data
def _fetch(url: str, path: Path, max_age_days: float, user_agent: str | None = None) -> str:
    """A public file, cached; a stale copy is kept if the fetch fails, and the error is the caller's to report."""
    if path.exists() and time.time() - path.stat().st_mtime < max_age_days * 86400:
        return path.read_text()
    from .data import http
    try:
        text = (http.get(url, timeout=60, user_agent=user_agent) if user_agent else http.get(url, timeout=60)).decode()
    except Exception:                                          # noqa: BLE001
        if path.exists():
            return path.read_text()
        raise
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return text


def vix_futures(cache: str | Path | None = None, extend: bool = True, today=None) -> pd.DataFrame:
    """The VIX futures record. pysystemtrade's file ends in March 2024; from there the record is continued from Cboe's
    own settlement files (v0.60). If that fails for any reason the record stops where pysystemtrade's does and
    attrs["extension_error"] says why: a hedge test on a shorter history, never on a guessed one."""
    from . import futures as fu
    cache = Path(cache or ROOT / ".cache" / "vix")
    f = fu.parse_carver(_fetch(CARVER_VIX, cache / "VIX.csv", 7))
    if not extend:
        return f
    try:
        return extend_vix_futures(f, cache=cache, today=today)
    except Exception as exc:                                    # noqa: BLE001 - the extension never costs the record it extends
        f.attrs["extension_error"] = f"{type(exc).__name__}: {exc}"[:240]
        return f


# ---------------------------------------------------------------- v0.60: the record after March 2024, from Cboe
CBOE_VX = "https://cdn.cboe.com/data/us/futures/market_statistics/historical_data/VX/VX_{}.csv"
VX_CODES = "FGHJKMNQUVXZ"            # the futures month letters, January to December
VX_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
VX_AHEAD = {"carry": 2, "price": 3, "forward": 4}     # calendar months ahead of the day: the record's own usual spacing
VX_OVERLAP = {"min_days": 20, "median": 0.20, "p90": 0.75}   # VIX points between Cboe's settle and the record, where both exist
VX_STALE_DAYS = 10                   # calendar days the newest Cboe settle may lag today before the extension is refused


def _add_months(yyyymm: int, k: int) -> int:
    y, m = divmod(int(yyyymm), 100)
    n = y * 12 + (m - 1) + k
    return (n // 12) * 100 + n % 12 + 1


def parse_vx(text: str, yyyymm: int) -> pd.Series:
    """One VIX future's daily settlement prices from Cboe's file for that contract (Trade Date, Futures, ..., Settle).
    Refuses a file that is not that contract's: every row must carry the contract's own label, such as "N (Jul 2024)"."""
    import io
    d = pd.read_csv(io.StringIO(text))
    if any(c not in d.columns for c in ("Trade Date", "Futures", "Settle")):
        raise ValueError(f"VX {yyyymm}: not Cboe's settlement layout ({list(d.columns)[:4]})")
    y, m = divmod(int(yyyymm), 100)
    label = f"{VX_CODES[m - 1]} ({VX_MONTHS[m - 1]} {y})"
    seen = set(d["Futures"].astype(str).str.strip())
    if seen != {label}:
        raise ValueError(f"VX {yyyymm}: expected rows labelled {label!r}, found {sorted(seen)[:3]}")
    s = pd.Series(pd.to_numeric(d["Settle"], errors="coerce").to_numpy(), index=pd.to_datetime(d["Trade Date"], format="%Y-%m-%d"))
    s = s[s > 0].sort_index()
    if s.index.has_duplicates or len(s) < 20 or not (5 < float(s.min()) and float(s.max()) < 150):
        raise ValueError(f"VX {yyyymm}: {len(s)} settles between {s.min() if len(s) else None} and {s.max() if len(s) else None} do not read as a VIX future")
    return s


def vx_contract(yyyymm: int, cache: Path, today: pd.Timestamp, get=None) -> tuple[pd.Series, pd.Timestamp]:
    """A contract's settles and its last trading day. Cboe names the file by that day: the Wednesday 30 days before the
    third Friday of the next month, or the Tuesday before it when a holiday moves either date (June 2024, March 2025,
    May 2026). A finished contract's file never changes and is cached for good; a live one is read again each day."""
    usual = vix_expiry(yyyymm)
    days = [usual, usual - pd.Timedelta(days=1)]
    days.sort(key=lambda d: not (cache / f"VX_{d.date()}.csv").exists())          # the name that worked before, first
    err = None
    for d in days:
        path, url = cache / f"VX_{d.date()}.csv", CBOE_VX.format(d.date())
        try:
            text = get(url) if get else _fetch(url, path, 3650 if d < today - pd.Timedelta(days=5) else 0.5, UA)
        except Exception as exc:                                # noqa: BLE001 - no file under this name: the other day is tried
            err = exc
            continue
        return parse_vx(text, yyyymm), d                        # a file that is there and is not this contract's stops the extension
    raise RuntimeError(f"VX {yyyymm}: no settlement file at {days[0].date()} or {days[1].date()} ({type(err).__name__}: {err})"[:200])


def extend_vix_futures(f: pd.DataFrame, cache: Path | None = None, today=None, get=None) -> pd.DataFrame:
    """pysystemtrade's record continued to the present from Cboe's per-contract settlement files.

    After the record's last day each day follows the contracts two, three and four calendar months ahead (carry, held,
    forward), the spacing the record itself usually keeps, so a tranche is still bought about four months out. Every
    contract's own settles are kept (attrs["cboe"]) so an option is marked on its own future until it is sold.

    All or nothing. Every contract month from the record's end to four months past today must be read, each file must
    be its own contract's, the newest settle must be recent, and where Cboe and the record both price a contract on the
    same day they must agree (VX_OVERLAP). Otherwise this raises and the caller keeps the shorter record."""
    cache = Path(cache or ROOT / ".cache" / "vix")
    today = pd.Timestamp(today).normalize() if today is not None else pd.Timestamp.now(tz="UTC").tz_localize(None).normalize()
    seam = f.index[-1]
    first = int(seam.year * 100 + seam.month)
    months = [_add_months(first, k) for k in range(1, 400)]
    months = [c for c in months if c <= _add_months(today.year * 100 + today.month, VX_AHEAD["forward"])]
    if not months:
        raise ValueError("the record already reaches today")
    series, expiry = {}, {}
    for c in months:
        series[c], expiry[c] = vx_contract(c, cache, today, get)
    wide = pd.DataFrame(series).sort_index()
    # where both price the same contract on the same day, they must be the same market
    rec = contracts(f)
    both = [(wide[c].reindex(rec.index) - rec[c]).abs().dropna() for c in wide.columns if c in rec.columns]
    gap = pd.concat(both) if both else pd.Series(dtype=float)
    if len(gap) < VX_OVERLAP["min_days"]:
        raise ValueError(f"only {len(gap)} days where Cboe and the record price the same contract; {VX_OVERLAP['min_days']} are needed to check one against the other")
    med, p90 = float(gap.median()), float(gap.quantile(0.9))
    if med > VX_OVERLAP["median"] or p90 > VX_OVERLAP["p90"]:
        raise ValueError(f"Cboe's settles and the record disagree where they overlap: median gap {med:.2f}, 90th percentile {p90:.2f} VIX points over {len(gap)} days")
    new = wide.loc[wide.index > seam]
    if not len(new) or (today - new.index[-1]).days > VX_STALE_DAYS:
        raise ValueError(f"Cboe's newest settle is {new.index[-1].date() if len(new) else None}, too old for {today.date()}")
    rows = {}
    for t in new.index:
        here = int(t.year * 100 + t.month)
        r = {}
        for role, k in VX_AHEAD.items():
            c = _add_months(here, k)
            px = new.at[t, c] if c in new.columns else np.nan
            r[role], r["m_" + role] = (float(px), float(c)) if np.isfinite(px) else (np.nan, float(c))
        rows[t] = r
    ext = pd.DataFrame.from_dict(rows, orient="index")[list(f.columns)]
    ext = ext[ext["price"].notna() & ext["forward"].notna()]
    if len(ext) < 0.95 * len(new):
        raise ValueError(f"only {len(ext)} of {len(new)} days after {seam.date()} have both the held and the forward contract")
    out = pd.concat([f, ext]).sort_index()
    out.attrs.update({"cboe": new, "expiry": expiry, "extended": {
        "from": str(ext.index[0].date()), "to": str(ext.index[-1].date()), "record_to": str(seam.date()), "contracts": len(months),
        "source": "Cboe per-contract settlement files (cdn.cboe.com, historical_data/VX)",
        "rule": "after the record's last day, the contracts two, three and four calendar months ahead",
        "overlap": {"days": int(len(gap)), "median_gap": med, "p90_gap": p90, "allowed": dict(VX_OVERLAP)}}})
    return out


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
    wide = long.pivot(index="day", columns="contract", values="px").sort_index()
    extra = f.attrs.get("cboe")                                 # v0.60: after the record's end, every contract's own settles
    if extra is not None and len(extra):
        wide = wide.combine_first(extra.reindex(wide.index))
    return wide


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
        exp = (f.attrs.get("expiry") or {}).get(c) or vix_expiry(c)    # v0.60: Cboe's own last trading day where it is known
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


# ------------------------------------------------------------------ the same idea in traded prices (Cboe's indices)
CBOE = "https://cdn-api.cboe.com/api/global/us_indices/daily_prices/{}_History.csv"
TRADED = {"vix_call": {"index": "VXTH", "name": "Cboe VIX Tail Hedge Index", "first": ("2006-03-31", 100.0), "min_rows": 4000,
                       "what": "the S&P 500 plus one-month VIX calls, bought each month at the ask in a weight set by the level of VIX futures"},
          "put": {"index": "PPUT", "name": "Cboe S&P 500 5% Put Protection Index", "first": ("1986-06-30", 100.0), "min_rows": 9000,
                  "what": "the S&P 500 plus a one-month put struck 5% under the index, rolled every month"}}
# The S&P 500 with dividends returned -37.0% in 2008 and +32.4% in 2013 (SPY: -36.8% and +32.3%); the price index, which
# leaves the dividends out, returned -38.5% and +29.6%. A base outside both windows is not the S&P 500 with dividends.
BASE_YEARS = {2008: (-0.376, -0.362), 2013: (0.317, 0.330)}
UA = "Mozilla/5.0 (buildout research)"


def parse_cboe(text: str, name: str, first: tuple[str, float] | None = None, min_rows: int = 0) -> pd.Series:
    """A Cboe index history file ("DATE,<NAME>", dates as MM/DD/YYYY) to a level series. Anything else is refused:
    these figures are published without a person reading them first, so the file has to look exactly as expected."""
    import io
    head = text.lstrip("\ufeff").splitlines()[0].strip() if text.strip() else ""
    if head.replace(" ", "").upper() != f"DATE,{name}":
        raise ValueError(f"{name}: the file's first line is {head[:40]!r}, not 'DATE,{name}'")
    d = pd.read_csv(io.StringIO(text.lstrip("\ufeff")), header=0, names=["date", "level"], dtype=str)
    day = pd.to_datetime(d["date"].str.strip(), format="%m/%d/%Y", errors="coerce")
    lv = pd.to_numeric(d["level"], errors="coerce")
    if day.isna().any() or lv.isna().any():
        raise ValueError(f"{name}: {int(day.isna().sum() + lv.isna().sum())} rows are not a date and a number")
    s = pd.Series(lv.to_numpy(float), index=pd.DatetimeIndex(day))
    if not s.index.is_monotonic_increasing or s.index.has_duplicates:
        raise ValueError(f"{name}: the dates are not in order, each once")
    if len(s) < min_rows:
        raise ValueError(f"{name}: {len(s)} rows, fewer than the {min_rows} its history has")
    if (s <= 0).any() or (s.pct_change().abs() > 0.30).any():
        raise ValueError(f"{name}: a level at or below zero, or a one-day move over 30%")
    if first is not None and (str(s.index[0].date()) != first[0] or abs(s.iloc[0] - first[1]) > 0.011):
        raise ValueError(f"{name}: starts {s.index[0].date()} at {s.iloc[0]:.2f}, not {first[0]} at {first[1]:.0f}")
    return s


def sp500_total_return() -> tuple[pd.Series, str]:
    """The S&P 500 with dividends, daily, from the first source that answers: the total-return index, then SPY with
    its dividends put back. Returns the level and the source's name."""
    from . import datahub
    errs = []
    for label, get in (("S&P 500 Total Return index (Yahoo, ^SP500TR)", lambda: datahub.yahoo("%5ESP500TR", years=22)),
                       ("SPY with dividends (Yahoo)", lambda: datahub.yahoo("SPY", years=22)),
                       ("SPY with dividends (Stooq)", lambda: datahub.stooq("SPY"))):
        try:
            f = get()
            if len(f) > 4000:
                return f["close"].astype(float), label
            errs.append(f"{label}: {len(f)} rows")
        except Exception as exc:                                # noqa: BLE001
            errs.append(f"{label}: {type(exc).__name__}")
    raise RuntimeError("no S&P 500 total return series: " + "; ".join(errs))


def _level(s: pd.Series, d: str):
    v = s.loc[:d]
    return float(v.iloc[-1]) if len(v) else None


def pair_stats(x: pd.Series, base: pd.Series, vix: pd.Series | None = None) -> dict:
    """An index against its base over the days both have: each calendar year, each named fall, the worst loss of each,
    and what a typical year of the difference costs. The difference is the cover, as it traded."""
    idx = x.index[x.index.isin(base.index)]                                # the days both series have
    x, b = x.reindex(idx), base.reindex(idx)
    ends_x, ends_b = x.groupby(idx.year).last(), b.groupby(idx.year).last()
    yx, yb = ends_x.pct_change().dropna(), ends_b.pct_change().dropna()          # full calendar years only: December close to December close
    last_year = idx[-1].year
    if idx[-1].month != 12 or idx[-1].day < 28:                                 # the year in progress is not a year
        yx, yb = yx[yx.index < last_year], yb[yb.index < last_year]
    diff = yx - yb
    n = len(idx) / 252
    dd = lambda s: float((1 - s / s.cummax()).max())
    out = {"from": str(idx[0].date()), "to": str(idx[-1].date()), "days": int(len(idx)),
           "cagr": {"index": float((x.iloc[-1] / x.iloc[0]) ** (1 / n) - 1), "base": float((b.iloc[-1] / b.iloc[0]) ** (1 / n) - 1)},
           "maxdd": {"index": dd(x), "base": dd(b)},
           "years": [[int(y), float(yx[y]), float(yb[y])] for y in yx.index],
           "median_year": float(diff.median()) if len(diff) else None, "mean_year": float(diff.mean()) if len(diff) else None,
           "years_paid": int((diff > 0).sum()), "years_counted": int(len(diff)),
           "best_year": [int(diff.idxmax()), float(diff.max())] if len(diff) else None, "episodes": []}
    for name, a, e in EPISODES:
        if pd.Timestamp(a) < idx[0] or pd.Timestamp(e) > idx[-1]:
            continue
        xa, xe, ba, be = _level(x, a), _level(x, e), _level(b, a), _level(b, e)
        row = {"name": name, "from": a, "to": e, "index": xe / xa - 1, "base": be / ba - 1}
        row["diff"] = row["index"] - row["base"]
        if vix is not None and len(vix.loc[a:e]):
            row["vix_start"], row["vix_high"] = float(vix.loc[a:e].iloc[0]), float(vix.loc[a:e].max())
        out["episodes"].append(row)
    covid = next((r["diff"] for r in out["episodes"] if r["name"].startswith("2020")), None)
    out["covid_in_typical_years"] = float(covid / -out["median_year"]) if covid is not None and out["median_year"] is not None and out["median_year"] < 0 else None
    return out


def traded(model: dict | None = None, texts: dict[str, str] | None = None, base: tuple[pd.Series, str] | None = None,
           vix: pd.Series | None = None, today: pd.Timestamp | None = None) -> dict:
    """Cboe's two cover indices against the S&P 500 with dividends, and beside the model's sleeves. `texts` and `base`
    are for tests; the daily run fetches them. Every check that fails raises: the caller records the reason and the
    page then says the block is missing, which is the honest state."""
    cache = ROOT / ".cache" / "cboe"
    lv, src = base if base is not None else sp500_total_return()
    lv = lv.dropna()
    lv.index = pd.DatetimeIndex(lv.index)
    checked = {}
    for y, (lo, hi) in BASE_YEARS.items():
        a, e = _level(lv, f"{y - 1}-12-31"), _level(lv, f"{y}-12-31")
        ret = e / a - 1 if a and e and lv.index[0] <= pd.Timestamp(f"{y - 1}-12-31") else None
        if ret is None or not lo <= ret <= hi:
            raise ValueError(f"the base's {y} return is {ret if ret is None else round(ret, 4)}, not the S&P 500's total return")
        checked[y] = float(ret)
    today = today or pd.Timestamp.now().normalize()
    out = {"source": "Cboe index history files (cdn-api.cboe.com), priced by Cboe from traded options", "base": src,
           "base_2008": checked[2008], "base_2013": checked[2013]}
    for k, spec in TRADED.items():
        text = texts[k] if texts is not None else _fetch(CBOE.format(spec["index"]), cache / f"{spec['index']}.csv", 0.5, UA)
        s = parse_cboe(text, spec["index"], spec["first"], spec["min_rows"])
        st = pair_stats(s, lv, vix)
        m = s.resample("ME").last().pct_change().dropna()
        mb = lv.reindex(s.index).ffill().resample("ME").last().pct_change().dropna()
        corr = float(m.corr(mb.reindex(m.index)))
        if st["days"] < 3000 or not corr > 0.3:
            raise ValueError(f"{spec['index']}: {st['days']} days in common with the base, monthly correlation {corr:.2f}")
        st.update({"index": spec["index"], "name": spec["name"], "what": spec["what"], "stale_days": int((today - s.index[-1]).days)})
        if model and model.get(k, {}).get("sleeve"):
            ms = model[k]["sleeve"]
            mc = next((e["sleeve"] for e in ms.get("episodes", []) if e["name"].startswith("2020")), None)
            st["model_covid_in_typical_years"] = float(mc / -ms["median_year"]) if mc is not None and ms.get("median_year") and ms["median_year"] < 0 else None
            both = [(e["name"], e["sleeve"], t["diff"]) for e in ms.get("episodes", []) for t in st["episodes"] if t["name"] == e["name"]]
            st["agreement"] = {"falls": len(both), "same_direction": int(sum((a > 0) == (b > 0) for _, a, b in both)),
                               "differ": [n for n, a, b in both if (a > 0) != (b > 0)]}
        out[k] = st
    return out


def build(records: dict[str, pd.Series], qqq_ret: pd.Series, vxf: pd.DataFrame | None = None, vix: pd.Series | None = None,
          traded_data: dict | None | bool = None) -> dict:
    """records: daily returns by name (the rule's record, the book held in full). qqq_ret: QQQ's daily total return.
    traded_data: None fetches Cboe's indices (the daily run), False skips them, a dict supplies them (tests)."""
    vxf = vxf if vxf is not None else vix_futures()
    vix = vix if vix is not None else vix_index()
    q = qqq_ret.dropna()
    level = (1 + q).cumprod()
    out = {"schema": 1, "priced": "modelled", "budget": BUDGET, "budgets": list(BUDGETS), "spread": SPREAD, "hold_months": HOLD_MONTHS,
           "assumptions": {"vix_strike": VIX_STRIKE, "put_strike": PUT_STRIKE, "put_days": PUT_DAYS, "vovs": list(VOVS), "skews": list(SKEWS),
                           "base": BASE, "ndx_over_vix": NDX_OVER_VIX},
           "sources": {"vix_futures": "pysystemtrade (R. Carver), multiple_prices_csv/VIX.csv", "vix": "Cboe VIX daily close (datasets/finance-vix)",
                       "index": "QQQ total return, the book's price files"}}
    # v0.60: where the futures record runs to, and whether it was continued past pysystemtrade's last day
    out["futures"] = {"from": str(vxf.index[0].date()), "to": str(vxf.index[-1].date()), "extended": vxf.attrs.get("extended"),
                      **({"extension_error": vxf.attrs["extension_error"]} if vxf.attrs.get("extension_error") else {})}
    if vxf.attrs.get("extended"):
        out["sources"]["vix_futures"] += f"; from {vxf.attrs['extended']['from']}, Cboe's per-contract settlement files"
    out["vix_call"] = {"label": "VIX calls, two to four months, struck 50% over the future",
                       "sleeve": sleeve_stats(vix_call_sleeve(vxf), q, vix),
                       "book": on_book(records, lambda b: vix_call_sleeve(vxf, budget=b)),
                       "sensitivity": _sensitivity(lambda m: vix_call_sleeve(vxf, vov=m), VOVS, "vov", q)}
    out["put"] = {"label": "Nasdaq-100 puts, two to four months, struck 20% under the index",
                  "sleeve": sleeve_stats(put_sleeve(level, vix), q, vix),
                  "book": on_book(records, lambda b: put_sleeve(level, vix, budget=b)),
                  "sensitivity": _sensitivity(lambda s: put_sleeve(level, vix, skew=s), SKEWS, "skew", q)}
    out["now"] = now(level, vix)
    if traded_data is not False:
        try:                                                    # v0.57: the same idea in traded prices; a failure here costs only this block
            out["traded"] = traded(out, vix=vix, **(traded_data or {}))
        except Exception as exc:                                # noqa: BLE001
            out["traded_error"] = f"{type(exc).__name__}: {exc}"[:240]
    return out
