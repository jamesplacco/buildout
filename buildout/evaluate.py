"""What the rule is worth, and whether its limits held (v0.51).

The walk-forward record says what the rule earned. It does not say what the rule added, because most of the
difference from holding the book in full is simply that the rule held less of it. Two questions an investment
committee asks first, answered here from the same daily series the record is built on:

  1. Against a benchmark that carries the same average exposure with no timing (a constant share of the book, the
     rest in cash), what did moving the size around add or cost? Stated with a confidence interval from a
     stationary bootstrap of paired days, so a difference that could be noise is called that.
  2. The size is set so that three forecasts stay inside three limits. Out of sample, did the realized numbers stay
     inside them? Realized volatility over every one-year window, the realized loss in a bad month, and the worst
     fall inside every one-year window, each against its limit.

Nothing here feeds the call. It reads the record and reports on it.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

BOOT_N = 2000                 # resamples
BOOT_BLOCK = 21               # mean block length in trading days: a month, so volatility clusters survive resampling
BOOT_SEED = 51
YEAR = 252
MONTH = 21


def matched(hold: pd.Series, cash: pd.Series, share: float) -> pd.Series:
    """A constant `share` of the book, the rest in cash, rebalanced daily: the rule's average exposure with no
    timing. Rebalancing a constant mix trades a few basis points of NAV a day; that cost is not charged, which
    flatters the benchmark slightly and so counts against the rule."""
    c = cash.reindex(hold.index).fillna(0.0)
    return (share * hold + (1.0 - share) * c).rename("matched")


def _sharpe(x: np.ndarray, c: np.ndarray, axis=None) -> np.ndarray | float:
    sd = x.std(axis=axis, ddof=1)
    return (x - c).mean(axis=axis) / np.where(sd > 0, sd, np.nan) * math.sqrt(YEAR)


def _maxdd(x: np.ndarray) -> np.ndarray:
    """Worst peak-to-trough fall along the last axis; the starting value counts as a peak."""
    lv = np.cumprod(1.0 + x, axis=-1)
    peak = np.maximum(np.maximum.accumulate(lv, axis=-1), 1.0)
    return (1.0 - lv / peak).max(axis=-1)


def _cagr(x: np.ndarray) -> np.ndarray:
    return np.exp(np.log1p(x).sum(axis=-1) * YEAR / x.shape[-1]) - 1.0


def stationary_index(n: int, resamples: int, block: int, rng: np.random.Generator) -> np.ndarray:
    """Politis and Romano's stationary bootstrap: each resample is n days drawn in runs whose lengths are geometric
    with mean `block`, wrapping at the end of the sample. Returns a (resamples, n) array of day positions."""
    new = rng.random((resamples, n)) < 1.0 / block
    new[:, 0] = True
    start = rng.integers(0, n, size=(resamples, n))
    idx = np.empty((resamples, n), dtype=np.int64)
    idx[:, 0] = start[:, 0]
    for t in range(1, n):
        idx[:, t] = np.where(new[:, t], start[:, t], (idx[:, t - 1] + 1) % n)
    return idx


def compare(a: pd.Series, b: pd.Series, cash: pd.Series, resamples: int = BOOT_N, block: int = BOOT_BLOCK, seed: int = BOOT_SEED) -> dict:
    """a less b on the same days: Sharpe ratio, return a year and worst loss, each with a 95% interval from the
    stationary bootstrap of paired days (the same days are drawn for both, so what they share cancels)."""
    D = pd.concat([a.rename("a"), b.rename("b"), cash.rename("c")], axis=1).dropna(subset=["a", "b"]).fillna(0.0)
    if len(D) < 2 * YEAR:
        return {"days": int(len(D))}
    xa, xb, c = D["a"].to_numpy(), D["b"].to_numpy(), D["c"].to_numpy()
    idx = stationary_index(len(D), resamples, block, np.random.default_rng(seed))
    A, Bm, C = xa[idx], xb[idx], c[idx]
    out = {"days": int(len(D)), "from": str(D.index[0].date()), "to": str(D.index[-1].date()), "resamples": resamples, "block_days": block}
    for key, fa, fb in (("sharpe", lambda: _sharpe(A, C, axis=1) - _sharpe(Bm, C, axis=1), float(_sharpe(xa, c) - _sharpe(xb, c))),
                        ("cagr", lambda: _cagr(A) - _cagr(Bm), float(_cagr(xa) - _cagr(xb))),
                        ("maxdd", lambda: _maxdd(A) - _maxdd(Bm), float(_maxdd(xa) - _maxdd(xb)))):
        d = fa()
        d = d[np.isfinite(d)]
        out[key] = {"diff": fb, "lo": float(np.quantile(d, 0.025)), "hi": float(np.quantile(d, 0.975)), "share_positive": float((d > 0).mean()), "resampled_median": float(np.median(d))}
    out["sharpe"]["distinguishable"] = bool(out["sharpe"]["lo"] > 0 or out["sharpe"]["hi"] < 0)
    # A worst loss is a property of one path. Resampling keeps each day's pair of returns and reorders the days in
    # runs, so its interval says what the two worst losses look like when the sell-offs unfold differently. If the
    # observed difference is not inside it with the same sign, the observed one owes something to this history's order.
    m = out["maxdd"]
    m["holds_when_resampled"] = bool((m["diff"] < 0 and m["hi"] < 0) or (m["diff"] > 0 and m["lo"] > 0))
    return out


def _summary(x: pd.Series, cash: pd.Series) -> dict:
    x = x.dropna()
    c = cash.reindex(x.index).fillna(0.0).to_numpy()
    v = x.to_numpy()
    return {"cagr": float(_cagr(v)), "vol": float(v.std(ddof=1) * math.sqrt(YEAR)), "sharpe": float(_sharpe(v, c)), "maxdd": float(_maxdd(v)),
            "y2022": float((1 + x.loc["2022"]).prod() - 1) if (x.index.year == 2022).any() else None}


def timing(decisions: pd.DataFrame, hold: pd.Series) -> dict:
    """Does the size anticipate anything? The size set at each month-end against the book's next month: its return
    and its realized volatility. A rule that manages risk should be smaller before volatile months (a negative
    correlation with next month's volatility); whether it is also smaller before good months is the cost."""
    if decisions is None or "size" not in decisions or len(decisions) < 24:
        return {"months": 0}
    h = hold.dropna()
    rows = []
    ends = list(decisions.index)
    for t, t1 in zip(ends, ends[1:] + [h.index[-1]]):
        w = h[(h.index > t) & (h.index <= t1)]
        if len(w) >= 10:
            rows.append((float(decisions.loc[t, "size"]), float((1 + w).prod() - 1), float(w.std(ddof=1) * math.sqrt(YEAR))))
    if len(rows) < 24:
        return {"months": len(rows)}
    a = np.array(rows)
    return {"months": int(len(a)), "corr_next_return": float(np.corrcoef(a[:, 0], a[:, 1])[0, 1]), "corr_next_vol": float(np.corrcoef(a[:, 0], a[:, 2])[0, 1]),
            "size_min": float(a[:, 0].min()), "size_max": float(a[:, 0].max()), "size_mean": float(a[:, 0].mean())}


def _runs(over: pd.Series, value: pd.Series, most: int = 6) -> list[dict]:
    """The stretches in which `over` is true: the first and last window-end date, how many windows, and the peak of
    `value` with its date (v0.52). Says when a limit was exceeded, not only how often."""
    out, start, prev = [], None, None
    for t, flag in over.items():
        if flag and start is None:
            start = t
        if not flag and start is not None:
            out.append((start, prev))
            start = None
        prev = t
    if start is not None:
        out.append((start, prev))
    rows = []
    for a, b in out:
        seg = value.loc[a:b]
        rows.append({"from": str(a.date()), "to": str(b.date()), "windows": int(len(seg)), "peak": float(seg.max()), "peak_date": str(seg.idxmax().date())})
    return sorted(rows, key=lambda r: -r["peak"])[:most]


def calibration(net: pd.Series, limits: dict) -> dict:
    """The rule's realized risk against its three limits, out of sample. Windows overlap, so the number of
    independent years is the span in years, not the count of windows."""
    x = net.dropna()
    out = {"days": int(len(x)), "years": float(len(x) / YEAR)}
    if len(x) < 2 * YEAR:
        return out
    rv = (x.rolling(YEAR).std(ddof=1) * math.sqrt(YEAR)).dropna()
    out["vol"] = {"limit": float(limits["vol"]), "realized": float(x.std(ddof=1) * math.sqrt(YEAR)), "worst_year": float(rv.max()), "median_year": float(rv.median()),
                  "share_above": float((rv > limits["vol"] + 1e-12).mean()), "windows": int(len(rv)),
                  "episodes": _runs(rv > limits["vol"] + 1e-12, rv)}        # v0.52: window-end dates of each stretch over the limit
    m = ((1 + x).rolling(MONTH).apply(np.prod, raw=True) - 1).dropna()
    k = max(1, int(math.floor(len(m) * 0.05)))
    worst = np.sort(m.to_numpy())[:k]
    out["month"] = {"limit": float(limits["es"]), "realized": float(-worst.mean()), "worst": float(-m.min()), "share_above": float((m < -limits["es"] - 1e-12).mean()), "windows": int(len(m))}
    lv = (1 + x).cumprod().to_numpy()
    dd = []
    for i in range(0, len(lv) - YEAR + 1, MONTH):                     # a one-year window starting every month
        w = lv[i:i + YEAR] / (lv[i - 1] if i else 1.0)
        dd.append(float((1.0 - w / np.maximum(np.maximum.accumulate(w), 1.0)).max()))
    a = np.array(dd)
    out["drawdown"] = {"limit": float(limits["dd"]), "worst_year": float(a.max()), "p95_year": float(np.quantile(a, 0.95)), "median_year": float(np.median(a)),
                       "share_above": float((a > limits["dd"] + 1e-12).mean()), "windows": int(len(a)), "whole_record": float(_maxdd(x.to_numpy()))}
    # Each limit is judged as it is defined. Volatility: no one-year window above it. The bad month: the limit is on an
    # average of the worst 5%, so the realized average is what is compared (single months may be worse). The bad
    # year: the limit is a one-in-twenty number, so up to 5% of windows may be over it.
    out["vol"]["held"] = bool(out["vol"]["share_above"] == 0)
    out["month"]["held"] = bool(out["month"]["realized"] <= limits["es"] + 1e-12)
    out["drawdown"]["held"] = bool(out["drawdown"]["share_above"] <= 0.05)
    out["held"] = bool(out["vol"]["held"] and out["month"]["held"] and out["drawdown"]["held"])
    out["held_count"] = int(out["vol"]["held"]) + int(out["month"]["held"]) + int(out["drawdown"]["held"])
    out["budget_used"] = {"vol": float(out["vol"]["worst_year"] / limits["vol"]), "month": float(out["month"]["realized"] / limits["es"]),
                          "drawdown": float(out["drawdown"]["worst_year"] / limits["dd"])}
    return out


def cadence(W: dict, limits: dict) -> dict:
    """The record sizes once a month; the live call sizes every day. Does it matter? (v0.53)

    Two versions of the same rule on the same days and the same costs: the size set at each month-end and held for
    the month (the record's headline), and the size set at every close and held the next session (what the daily
    call would have held). For each: the summary, the three limits out of sample, and the trading it took. Then the
    daily version less the monthly one, with intervals from the same paired bootstrap as the rest of this file.

    `rework` answers the memo's own test with the daily version, which is the rule as it is run: a limit exceeded in
    more than one in twenty one-year windows is due for rework. `buffer` is how much smaller every size would have
    had to be for realized volatility to stay inside its limit in every window. It is computed on this sample after
    the fact, so it is a starting point for a test, not a parameter."""
    pol, cash = W["policies"], W["cash"]
    m, d = pol["call"], pol["call_daily"]
    out = {"schema": 1}
    for key, (g, n, meta) in (("monthly", m), ("daily", d)):
        k = calibration(n, limits)
        out[key] = {**_summary(n, cash), "calibration": k, "turnover_yr": float(meta.get("turnover_yr", float("nan"))), "avg_size": float(meta.get("avg_gross", float("nan"))),
                    "cost_yr": float(_cagr(g.dropna().to_numpy()) - _cagr(n.dropna().to_numpy()))}
    out["daily"].update(days_sized=int(d[2].get("days_sized", 0)), days_fell_back=int(d[2].get("days_fell_back", 0)),
                        avg_abs_size_change=float(d[2].get("avg_abs_size_change", float("nan"))))
    out["daily_vs_monthly"] = compare(d[1], m[1], cash)
    if "held_daily" in W:                                 # the size each version held, session by session, for the chart
        hm, hd = W["held"]["size"].astype(float), W["held_daily"].astype(float)
        out["sizes"] = [[str(t.date()), round(float(hm.loc[t]), 4), round(float(hd.loc[t]), 4)] for t in hd.index]
        gap = (hd - hm)
        out["largest_gap"] = {"date": str(gap.abs().idxmax().date()), "monthly": float(hm.loc[gap.abs().idxmax()]), "daily": float(hd.loc[gap.abs().idxmax()])}
    kd = out["daily"]["calibration"]
    if kd.get("vol"):
        over = [name for name, key in (("volatility", "vol"), ("bad-year loss", "drawdown")) if kd[key]["share_above"] > REWORK_SHARE]
        out["rework"] = {"line": REWORK_SHARE, "due": bool(over), "limits": over,
                         "monthly_due": bool(out["monthly"]["calibration"]["vol"]["share_above"] > REWORK_SHARE or out["monthly"]["calibration"]["drawdown"]["share_above"] > REWORK_SHARE)}
        worst = kd["vol"]["worst_year"]
        out["buffer"] = {"size_multiple": float(min(1.0, limits["vol"] / worst)) if worst > 0 else 1.0, "in_sample": True}
    return out


REWORK_SHARE = 0.05               # the memo's line: a limit exceeded in more than one in twenty one-year windows is reworked


def build(W: dict, limits: dict) -> dict:
    """W is track.walk_forward()'s result for the point-in-time record. `limits` holds vol, es and dd."""
    pol, cash = W["policies"], W["cash"]
    call, hold = pol["call"][1], pol["hold"][1]
    share = float(pol["call"][2]["avg_gross"])
    bench = matched(hold, cash, share)
    out = {"schema": 1, "share": share, "rule": _summary(call, cash), "matched": _summary(bench.reindex(call.dropna().index), cash), "hold": _summary(hold, cash),
           "vs_matched": compare(call, bench, cash), "vs_hold": compare(call, hold, cash),
           "timing": timing(W.get("decisions"), hold), "calibration": calibration(call, limits),
           "method": (f"The matched benchmark holds {share:.0%} of the book every day (the rule's average) and the rest in cash, with no trading cost charged. "
                      f"Intervals are 95%, from {BOOT_N:,} stationary-bootstrap resamples of paired days with a mean run of {BOOT_BLOCK} days (seed {BOOT_SEED}).")}
    if "call_short" in pol:
        out["short_vs_hold"] = compare(pol["call_short"][1], hold, cash)
    return out
