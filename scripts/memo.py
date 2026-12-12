"""The investment memo (v0.51): docs/MEMO.md, written from the day's published files.

    python scripts/memo.py                       # reads site/data and ledger/, writes docs/MEMO.md
    python scripts/memo.py --check               # exit 1 if docs/MEMO.md is not what the files now give

One page a reader can judge the work by: the recommendation, what the rule is, the evidence for it, what would
hurt, what would change the call, and what is not known. Every number comes from site/data/book.json,
site/data/track.json and the ledger's newest entry, so the memo cannot drift from the site. The daily run writes it
after the record. Nothing is typed in by hand; a section whose data is missing is left out and says so.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPANY = {"MSFT": "Microsoft", "AMZN": "Amazon", "GOOGL": "Alphabet", "NVDA": "Nvidia", "META": "Meta", "TSLA": "Tesla", "AVGO": "Broadcom", "ORCL": "Oracle", "SPCX": "SpaceX"}
LIMIT = {"drawdown_cap": "the limit on the loss in a bad year", "vol_target": "the volatility limit", "es_budget": "the limit on the loss in a bad month", "gross_cap": "the leverage limit"}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MINUS = "−"


def day(iso: str | None) -> str:
    if not iso:
        return "n/a"
    y, m, d = iso[:10].split("-")
    return f"{MONTHS[int(m) - 1]} {int(d)}, {y}"


def month(iso: str) -> str:
    y, m, _ = iso[:10].split("-")
    return f"{MONTHS[int(m) - 1]} {y}"


def pct(v, d: int = 0) -> str:
    return "n/a" if v is None else f"{v * 100:.{d}f}%"


def spct(v, d: int = 1) -> str:
    return "n/a" if v is None else f"{'+' if v >= 0 else MINUS}{abs(v) * 100:.{d}f}%"


def pts(v, d: int = 1) -> str:
    return f"{'+' if v >= 0 else MINUS}{abs(v) * 100:.{d}f} pts"


def snum(v, d: int = 2) -> str:
    return "n/a" if v is None else f"{'\u2212' if v < 0 else '+'}{abs(v):.{d}f}"


def num(v, d: int = 2) -> str:
    return "n/a" if v is None else f"{v:.{d}f}"


def snum(v, d: int = 2) -> str:
    return f"{'+' if v >= 0 else MINUS}{abs(v):.{d}f}"


def table(head: list[str], rows: list[list[str]]) -> str:
    out = ["| " + " | ".join(head) + " |", "|" + "|".join(["---"] + ["---:"] * (len(head) - 1)) + "|"]
    return "\n".join(out + ["| " + " | ".join(r) + " |" for r in rows])


def render(B: dict, T: dict, call_row: dict | None) -> str:
    L, S, R = B["limits"], B["sizes"], B["risk"]
    size, full = B["size"], next((r for r in B.get("frontier", []) if abs(r["gross"] - 1.0) < 1e-9), None)
    c = (call_row or {}).get("call") or {}
    bond_off = c.get("bond_hedge", "off") == "off"
    W = T["pit"]
    P, Q = W["policies"], W["bench"]
    C, Hd = P["call"]["net"], P["hold"]["net"]
    EV, LV = T.get("evaluation"), T.get("live") or {}
    o: list[str] = []
    add = o.append

    add("# Buildout: investment memo")
    add("")
    add(f"*Prices through {day(B['asof'])}. Written by `scripts/memo.py` from the day's published files and rewritten by each daily run, "
        "so it carries the same numbers as the [live site](https://jamesplacco.github.io/buildout/). A model portfolio: not personal positions, not investment advice.*")
    add("")
    add("## Recommendation")
    add("")
    alt = f", or hold all of it and short Nasdaq-100 futures worth **{pct(full['short'])} of NAV**" if full and full.get("short") else ""
    bond = ("No bond hedge." if bond_off else
            f"Bond hedge on: long 20-year Treasuries worth {pct(c['bond_ratio'])} of the stock position, for as long as bonds move opposite to stocks."
            if isinstance(c.get("bond_ratio"), (int, float)) else "Bond hedge on.")
    add(f"Hold **{pct(size)} of full size** in the nine-stock AI book and the rest in cash{alt}. {bond}")
    add("")
    add(f"The size is set by {LIMIT.get(B['binding'], B['binding'])}. Fully invested, the book would lose about {pct(B['at_full']['drawdown95'])} in a one-in-twenty year, "
        f"against a limit of {pct(L['max_drawdown'])}. Volatility ({pct(R['vol'])} against {pct(L['vol_target'])}) and the loss in a bad month "
        f"({pct(B['tail']['es95']['governing'])} against {pct(L['es_budget'])}) are over their limits as well.")
    if call_row:
        add("")
        add(f"Ledger entry {call_row.get('seq')}, made on the {day(call_row.get('data_asof'))} close, in force from {day(call_row.get('effective_from'))}.")
        fl = next((f for f in LV.get("flagged") or [] if f.get("seq") == call_row.get("seq")), None)
        if fl:                                           # v0.52: this entry was sized on part of a session; say so where the call is stated
            w = fl.get("whole") or {}
            add("")
            add(f"**This entry is flagged.** It was {fl['why']}. It stays in the ledger as written. "
                + (f"On the whole session the same engine gives {pct(w['size'], 1)} of full size with the bond hedge {w.get('bond_hedge', 'off')} "
                   f"(logged: {pct(fl['size'], 1)}, bond hedge {fl.get('bond_hedge', 'off')})." if w.get("size") is not None else
                   "What the whole session gives is computed by the next daily run.")
                + " From v0.52 a row for a session that has not closed is dropped before the call is sized.")
    add("")
    add("## What this is")
    add("")
    add("- **A sizing and hedging rule for a concentrated position.** It takes the book as given and answers one question each trading day: how much of it can be held inside three stated risk limits, and what hedge would let all of it be held.")
    add("- **Not a stock-picking case.** The memo does not argue that spending on AI infrastructure persists or that these nine companies capture it. That is the thesis the book expresses; this is the discipline for holding it.")
    add("- **Not a forecast.** A forecasting model is tested every month against simply holding. It has not earned a say, so it has none.")
    add("")
    add("## The book")
    add("")
    beta = {b["name"]: b.get("market") for b in B.get("betas", [])}
    rows = sorted(R["contributions"], key=lambda r: (-r["weight"], -r["share"]))
    add(table(["Stock", "Weight", "Share of risk", "Beta to Nasdaq-100"], [[f"{COMPANY.get(r['name'], r['name'])} ({r['name']})", pct(r["weight"]), pct(r["share"]), num(beta.get(r["name"]))] for r in rows]))
    add("")
    add(f"Nine names, but close to one bet: {pct(R['variance_share']['market'])} of the book's variance is the Nasdaq-100, and the nine behave like {num(R['effective_bets'], 1)} independent positions. "
        f"Measured on daily prices from {day(B['from'])}.")
    add("")
    add("## The rule")
    add("")
    add("1. **Measure** the risk of the book held in full, each day, on the nine stocks' own prices.")
    add("2. **Apply three limits.** The call is the smallest share any of them allows.")
    add("3. **Offer the hedged alternative:** all of the book, with the smallest Nasdaq-100 short that meets the same limits.")
    add("4. **Bonds only when they hedge:** Treasuries are added only while they move opposite to stocks.")
    add("5. **Record first.** Each call is written to a hash-chained ledger before the session it applies to.")
    add("")
    add(table(["Measure", "Limit", "Fully invested today", "Share it allows"], [
        ["Loss in a bad year (one-in-twenty, peak to trough)", pct(L["max_drawdown"]), pct(B["at_full"]["drawdown95"]), pct(min(S["drawdown_cap"], 1.0))],
        ["Volatility (a year)", pct(L["vol_target"]), pct(R["vol"]), pct(min(S["vol_target"], 1.0))],
        ["Loss in a bad month (average of the worst 5%)", pct(L["es_budget"]), pct(B["tail"]["es95"]["governing"]), pct(min(S["es_budget"], 1.0))]]))
    add("")
    add(f"The limits are set by hand (`config.toml`). Cash earns the {'3-month Treasury bill' if L.get('cash_series') == 'DGS3MO' else '2-year Treasury'} yield ({pct(L['cash_rate'], 2)}).")
    add("")
    add("## Evidence")
    add("")
    add(f"A simulation, not an account: {day(C['from'])} to {day(C['to'])}, each month sized only on what was known then, trading costs charged. "
        "Each January the nine stocks are the most traded of sixteen AI candidates, chosen on earlier data.")
    add("")
    rec = [["The rule", spct(C["cagr"]), pct(C["vol"]), num(C["sharpe"]), pct(C["maxdd"]), spct(C["y2022"], 0)]]
    if "call_short" in P:
        n = P["call_short"]["net"]
        rec.append(["The rule with the index short", spct(n["cagr"]), pct(n["vol"]), num(n["sharpe"]), pct(n["maxdd"]), spct(n["y2022"], 0)])
    rec += [["Held in full", spct(Hd["cagr"]), pct(Hd["vol"]), num(Hd["sharpe"]), pct(Hd["maxdd"]), spct(Hd["y2022"], 0)],
            ["Nasdaq-100", spct(Q["cagr"]), pct(Q["vol"]), num(Q["sharpe"]), pct(Q["maxdd"]), spct(Q["y2022"], 0)]]
    add(table(["", "Return a year", "Volatility", "Sharpe ratio", "Worst loss", "2022"], rec))
    add("")
    if EV and EV.get("vs_matched", {}).get("sharpe") and EV.get("calibration", {}).get("vol"):
        V, M, RR, K = EV["vs_matched"], EV["matched"], EV["rule"], EV["calibration"]
        add("### What the rule adds")
        add("")
        add(f"Most of the gap to holding in full is that the rule held less. The fair benchmark holds the rule's average share, {pct(EV['share'])} of the book, every day with no timing.")
        add("")
        add(table(["", "Return a year", "Sharpe ratio", "Worst loss"], [
            ["The rule", spct(RR["cagr"]), num(RR["sharpe"]), pct(RR["maxdd"])],
            [f"A constant {pct(EV['share'])} of the book", spct(M["cagr"]), num(M["sharpe"]), pct(M["maxdd"])],
            ["Difference", pts(V["cagr"]["diff"]), snum(V["sharpe"]["diff"]), pts(V["maxdd"]["diff"])],
            ["95% interval", f"{pts(V['cagr']['lo'])} to {pts(V['cagr']['hi'])}", f"{snum(V['sharpe']['lo'])} to {snum(V['sharpe']['hi'])}", "one history"]]))
        add("")
        verdict = ("is outside what chance alone produces" if V["sharpe"].get("distinguishable") else "is not distinguishable from zero")
        dd = V["maxdd"]
        ddtxt = (f"The worst loss was {abs(dd['diff']) * 100:.1f} points {'shallower' if dd['diff'] < 0 else 'deeper'} in this history"
                 + ("." if dd.get("holds_when_resampled") or dd["diff"] > 0 else f", but when the same days are resampled in a different order the two come out about the same (median difference {pts(dd.get('resampled_median', 0.0))}), so that advantage depends on how the sell-offs unfolded."))
        add(f"The Sharpe difference {verdict}. The timing gave up {abs(V['cagr']['diff']) * 100:.1f} points of return a year. {ddtxt} **The rule is risk control, not a source of return.**")
        add("")
        add("### Did the limits hold")
        add("")
        yes = lambda ok, t: ("Yes" if ok else "No") + (": " + t if t else "")  # noqa: E731
        add(table(["Measure", "Limit", "Realized, typical", "Realized, worst", "Held?"], [
            ["Volatility, over a year", pct(K["vol"]["limit"]), pct(K["vol"]["median_year"]), pct(K["vol"]["worst_year"]), yes(K["vol"]["held"], "no window over" if K["vol"]["held"] else f"over in {pct(K['vol']['share_above'])} of windows")],
            ["Loss in a bad month (average of the worst 5%)", pct(K["month"]["limit"]), pct(K["month"]["realized"]), f"{pct(K['month']['worst'])} (the single worst)", yes(K["month"]["held"], "the limit is on the average")],
            ["Loss in a bad year (peak to trough)", pct(K["drawdown"]["limit"]), pct(K["drawdown"]["median_year"]), pct(K["drawdown"]["worst_year"]), yes(K["drawdown"]["held"], "no window over" if K["drawdown"]["share_above"] == 0 else f"over in {pct(K['drawdown']['share_above'])} of windows")]]))
        add("")
        u = K["budget_used"]
        eps = sorted(K["vol"].get("episodes") or [], key=lambda e: e["from"])
        if eps:
            add("Volatility was over its limit in the one-year windows ending "
                + "; ".join(f"{month(e['from'])} to {month(e['to'])} (peak {pct(e['peak'], 1)})" if month(e["from"]) != month(e["to"]) else f"{month(e['from'])} (peak {pct(e['peak'], 1)})" for e in eps[:4]) + ".")
            add("")
        add(f"{'All three limits held' if K['held'] else ['None', 'One', 'Two'][K['held_count']] + ' of the three held'} over {K['years']:.1f} years, out of sample. "
            f"At its worst the rule used {pct(u['vol'])} of the volatility limit, {pct(u['month'])} of the bad-month limit and {pct(u['drawdown'])} of the bad-year limit. "
            "The sample is a strong market for these stocks; a weaker one would use more.")
        add("")
        CD = T.get("cadence") or {}
        if (CD.get("daily") or {}).get("calibration", {}).get("vol"):       # v0.53: the same rule sized at every close, as the live call is
            Dy, Mo = CD["daily"], CD["monthly"]
            kd, km = Dy["calibration"], Mo["calibration"]
            over = lambda k: "none" if k["vol"]["share_above"] == 0 else pct(k["vol"]["share_above"], 1 if k["vol"]["share_above"] < 0.01 else 0)  # noqa: E731
            add("### Sized every day, as the live call is")
            add("")
            add("The record above sets the size once a month and holds it; the live call sets it at every close. The same rule, days and costs, sized both ways:")
            add("")
            add(table(["Sized", "Volatility, worst year", f"Windows over {pct(kd['vol']['limit'])}", "Bad month (worst 5%)", "Worst fall in a year", "Return a year", "Sharpe", "Trading a year"], [
                ["Once a month (the record)", pct(km["vol"]["worst_year"], 1), over(km), pct(km["month"]["realized"], 1), pct(km["drawdown"]["worst_year"], 1), spct(Mo["cagr"]), num(Mo["sharpe"]), f"{Mo['turnover_yr']:.1f}x NAV"],
                ["Every day (the live call)", pct(kd["vol"]["worst_year"], 1), over(kd), pct(kd["month"]["realized"], 1), pct(kd["drawdown"]["worst_year"], 1), spct(Dy["cagr"]), num(Dy["sharpe"]), f"{Dy['turnover_yr']:.1f}x NAV"]]))
            add("")
            V2 = CD.get("daily_vs_monthly") or {}
            if V2.get("cagr"):
                add(f"Daily sizing changed the return by {pts(V2['cagr']['diff'])} a year after costs (95% interval {pts(V2['cagr']['lo'])} to {pts(V2['cagr']['hi'])}) "
                    f"and the Sharpe ratio by {snum(V2['sharpe']['diff'])} ({snum(V2['sharpe']['lo'])} to {snum(V2['sharpe']['hi'])})"
                    f"{'' if V2['sharpe'].get('distinguishable') else ', not distinguishable from zero'}. The headline record stays the monthly one for now; they are the same rule.")
                add("")
    else:
        add("*The comparison with a constant-exposure benchmark and the check of the limits out of sample are computed by the daily run and appear here after its next pass.*")
        add("")
    if LV.get("calls"):
        add(f"**Live record.** {LV['calls']} calls logged since {day(LV.get('first_effective') or LV.get('first_call'))}; "
            f"{spct(LV.get('total'))} over {LV.get('marked_days', 0)} trading days. Too short to judge, and the only part of the record that cannot be flattered.")
        cv = LV.get("coverage") or {}
        if cv.get("sessions"):
            missed = cv.get("missed") or []
            add("")
            add(f"**Reliability.** A call was logged on {cv['called']} of the {cv['sessions']} closes since {day(cv['from'])}"
                + (f"; none on {', '.join(day(d).rsplit(',', 1)[0] for d in missed[:8])}{' and ' + str(len(missed) - 8) + ' more' if len(missed) > 8 else ''}. "
                   "On a missed close the call before it stayed in force; the cause of each is in the failure log." if missed else "."))
        add("")
    add("## What would hurt")
    add("")
    sc = B.get("scenarios") or []
    if sc:
        add(table(["Stated scenario", "Nasdaq-100", "Book, fully invested", f"At the call's size ({pct(size)})", "Fully invested, with the index short"],
                  [[s["scenario"], spct(s.get("nasdaq"), 0), spct(s["book"], 0), spct(s["book"] * size, 0), spct(s.get("with_nasdaq_hedge"), 0)] for s in sc]))
        add("")
    add("- **The limits are forecasts, not stops.** A gap or a jump in correlation can take a real loss past a modelled one.")
    sens = ((B.get("sensitivity") or {}).get("models") or {}).get("rows") or []
    if sens:
        lo, hi = min(r["size"] for r in sens), max(r["size"] for r in sens)
        add(f"- **The size depends on the loss model.** Under seven alternative models of the same limit (fat tails, clustered volatility, no equity premium, today's volatility and others) the allowed size runs from {pct(lo)} to {pct(hi)}.")
    add("- **The stocks were chosen with hindsight.** The list of sixteen candidates was written in 2026, so companies that failed never appear. Read the record as evidence about the rule, not about the stocks.")
    add("- **The index short is a bet on stock selection.** It removes the market's part of a loss and keeps the part specific to these nine.")
    add("")
    add("## What would change the call")
    add("")
    add("- **Size up** when the book's measured risk falls back inside its limits.")
    add("- **Bonds return** as the hedge when they move opposite to stocks again and inflation cools." if bond_off else
        "- **The bond hedge comes off** when bonds stop moving opposite to stocks (the 63-day correlation the call reads).")
    add("- **The rule itself is reworked** if a limit is breached in more than one in twenty one-year windows, or if the comparison with the constant-exposure benchmark turns distinguishably negative.")
    Kc = (EV or {}).get("calibration") or {}
    CDr = T.get("cadence") or {}
    kdv = ((CDr.get("daily") or {}).get("calibration") or {}).get("vol")
    if kdv and Kc.get("vol"):                                             # v0.53: the test, applied to the rule as it is run (sized every day)
        kv = Kc["vol"]
        if (CDr.get("rework") or {}).get("due"):
            buf = (CDr.get("buffer") or {}).get("size_multiple")
            add(f"- **By that test the volatility limit is due for rework.** Sized every day, as the live call is, realized volatility was still over {pct(kdv['limit'])} in "
                f"{pct(kdv['share_above'])} of one-year windows, at worst {pct(kdv['worst_year'], 1)} (sized monthly: {pct(kv['share_above'])}, {pct(kv['worst_year'], 1)}). "
                + (f"Every size {pct(1 - buf)} smaller would have kept every window inside; that is read off this sample after the fact and is where a test starts, not a setting. " if buf and buf < 1 else "")
                + f"Until the rework is tested, read {pct(kdv['limit'])} as a target the rule has overshot by up to {pct(kdv['worst_year'] / kdv['limit'] - 1)}, not as a ceiling.")
        elif kv.get("share_above", 0) > 0.05:
            # v0.55: the first real run wrote "over 20% in none of one-year windows"; a clean pass is said as one
            inside = (f"realized volatility stayed inside {pct(kdv['limit'])} in every one-year window, at worst {pct(kdv['worst_year'], 1)}" if kdv["share_above"] == 0 else
                      f"realized volatility was over {pct(kdv['limit'])} in {pct(kdv['share_above'], 1 if kdv['share_above'] < 0.01 else 0)} of one-year windows, at worst {pct(kdv['worst_year'], 1)}")
            add((f"- **The volatility limit passes that test at the cadence the call is made.** Sized every day, {inside}. "
                 f"The monthly record is outside the line ({pct(kv['share_above'])} of windows, {pct(kv['worst_year'], 1)}) because it holds a size for a month while volatility rises. "
                 + (f"Read {pct(kdv['limit'])} as a target that has been overshot by up to {pct(kdv['worst_year'] / kdv['limit'] - 1)}, not as a ceiling." if kdv["worst_year"] > kdv["limit"] else "")).rstrip())
    elif Kc.get("vol") and Kc["vol"].get("share_above", 0) > 0.05:        # v0.52: the test above, applied; the memo does not move its own line
        kv = Kc["vol"]
        add(f"- **By that test the volatility limit is due for rework.** Realized volatility was over {pct(kv['limit'])} in {pct(kv['share_above'])} of one-year windows, "
            f"at worst {pct(kv['worst_year'], 1)}. The record sets the size once a month and the live call sets it every day, so the record cannot show whether "
            f"the daily call would have stayed inside; that test has not been run. Until it has, read {pct(kv['limit'])} as a target the rule has overshot by up to "
            f"{pct(kv['worst_year'] / kv['limit'] - 1)}, not as a ceiling.")
    if Kc.get("drawdown") and Kc["drawdown"].get("share_above", 0) > 0.05:
        kd = Kc["drawdown"]
        add(f"- **By that test the bad-year limit is due for rework.** The fall inside a year was over {pct(kd['limit'])} in {pct(kd['share_above'])} of one-year windows, at worst {pct(kd['worst_year'], 1)}.")
    add("")
    add("## Limitations")
    add("")
    for s in (B.get("limitations") or [])[:7]:
        add(f"- {s}")
    add("")
    add("## Check it")
    add("")
    add("```bash")
    add("pip install -e \".[dev]\" && pytest -q        # the tests need no data and no keys")
    add("python -m buildout ledger verify             # recompute the ledger's hash chain")
    add("python scripts/memo.py --check               # this memo is what the published files give")
    add("```")
    add("")
    add("Method and every hand-set value: [docs/REFERENCE.md](REFERENCE.md). Every mistake found so far: the failure log on the site's Memos desk and [CHANGELOG.md](../CHANGELOG.md).")
    return "\n".join(o) + "\n"


def load(root: Path = ROOT) -> tuple[dict, dict, dict | None]:
    B = json.loads((root / "site" / "data" / "book.json").read_text())
    T = json.loads((root / "site" / "data" / "track.json").read_text())
    lines = [ln for ln in (root / "ledger" / "calls.jsonl").read_text().splitlines() if ln.strip()] if (root / "ledger" / "calls.jsonl").exists() else []
    row = json.loads(lines[-1]) if lines else None
    if row and row.get("data_asof") != B.get("asof"):            # the memo's call is the book's; a ledger entry for another day is not cited as it
        row = None
    # v0.52: the live record's own file is the newer one (coverage, flagged entries); the ledger names the flagged
    # entries even before a run has written them there
    lp = root / "site" / "data" / "live.json"
    if lp.exists():
        lv = json.loads(lp.read_text())
        if lv.get("calls", 0) >= (T.get("live") or {}).get("calls", 0):
            T["live"] = {**(T.get("live") or {}), **lv}
    if lines and not (T.get("live") or {}).get("flagged"):
        sys.path.insert(0, str(root))
        from buildout import ledger
        fl = ledger.flagged([json.loads(ln) for ln in lines])
        if fl:
            T.setdefault("live", {})["flagged"] = fl
    return B, T, row


README_START = "<!-- record:start (written by scripts/memo.py from site/data; the daily run rewrites this block) -->"
README_END = "<!-- record:end -->"


def readme_block(T: dict) -> str:
    """The record table at the top of the README, from the day's track.json (v0.55). It was typed in by hand and said
    "as of Nov 19" three weeks later; the first page a visitor to the repository reads should not be the stale one."""
    P = T["pit"]["policies"]
    C, Hd, Q = P["call"]["net"], P["hold"]["net"], T["pit"]["bench"]
    rows = [["The rule: hold what the limits allow", spct(C["cagr"]), pct(C["maxdd"]), num(C["sharpe"])]]
    if "call_short" in P:
        n = P["call_short"]["net"]
        rows.append(["The rule with the index short", spct(n["cagr"]), pct(n["maxdd"]), num(n["sharpe"])])
    rows += [["The nine stocks held in full", spct(Hd["cagr"]), pct(Hd["maxdd"]), num(Hd["sharpe"])], ["Nasdaq-100", spct(Q["cagr"]), pct(Q["maxdd"]), num(Q["sharpe"])]]
    return "\n".join([README_START, f"Figures are through {day(T['asof'])}, from the day's published files; the daily run rewrites this table.", "",
                      table([f"{month(C['from'])} to {month(C['to'])}, after costs", "Return a year", "Worst loss", "Sharpe ratio"], rows), README_END])


def readme_text(old: str, T: dict) -> str:
    """`old` with the block between the two markers replaced; unchanged if the markers are not both there."""
    if README_START not in old or README_END not in old:
        return old
    i, j = old.index(README_START), old.index(README_END) + len(README_END)
    return old[:i] + readme_block(T) + old[j:]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "docs" / "MEMO.md"))
    ap.add_argument("--readme", default=str(ROOT / "README.md"))
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    B, T, row = load()
    text = render(B, T, row)
    out, rd = Path(a.out), Path(a.readme)
    readme = readme_text(rd.read_text(), T) if rd.exists() else None
    if a.check:
        if not out.exists() or out.read_text() != text:
            print(f"{out} is not what the published files give; run scripts/memo.py")
            sys.exit(1)
        if readme is not None and rd.read_text() != readme:
            print(f"{rd}: the record table is not what the published files give; run scripts/memo.py")
            sys.exit(1)
        print(f"{out} is current")
        return
    out.write_text(text)
    if readme is not None and rd.read_text() != readme:
        rd.write_text(readme)
        print("wrote the record table in", rd)
    print("wrote", out, f"({len(text.splitlines())} lines)")


if __name__ == "__main__":
    main()
