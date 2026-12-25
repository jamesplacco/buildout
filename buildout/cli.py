"""Command line.

  python -m buildout demo                       synthetic market with known answers (no data needed)
  python -m buildout macro --out site/data      free FRED regime monitor: Nasdaq-100 vs the long Treasury
  python -m buildout cost  --config config.toml Databento cost estimate before any paid pull
  python -m buildout run   --config config.toml full book run on Databento data, writes report.json
  python -m buildout capex GOOGL MSFT --ua "Name email" [--json site/data/capex.json]
  python -m buildout kalshi KXFED               prediction-market probabilities for a series
  python -m buildout status --out site/data     freshness and sanity checks on every output, for the page
  python -m buildout research --out site/data   155 years of public data: when bonds hedge, fat tails, base rates
  python -m buildout journal decisions.json     score an exported decision journal: calibration, alpha, luck
  python -m buildout brain --out site/data      measured links between oil, CPI, yields, stocks, VIX and gold, by regime
  python -m buildout buyside --out site/data    the field manual's engine: regime and gross, hedge selector, fat tails, replays
  python -m buildout feeds --out site/data      Noteworthy: RSS, Substack, Telegram, X (with a token), Reddit, HN, news
  python -m buildout sources --out site/data    the registry of every source the engine and the page read
  python -m buildout mcp --data site/data       MCP server on stdio: research, risk and reasoning tools, never orders
  python -m buildout engine --out site/data     run the offline engines (valuation, causal, hedges, decision loop) and the manifest
  python -m buildout ooda --out site/data       the decision loop alone: observe, orient, decide, act
  python -m buildout labs --out site/data       the labs: trend rules, oscillators, valuation, regimes, GARCH, spreads, calendar
  python -m buildout mind --out site/data       the mind: one graph of the brain and the engine
  python -m buildout think "Is AI a bubble?"    ask the mind; prints the claim, the verdict, the evidence and the decision
  python -m buildout think "If oil spikes, what happens to the book?"   a what-if over the belief network
  python -m buildout ml --out site/data         machine learning, judged honestly: purged walk-forward, CPCV, conformal, analogs
  python -m buildout reality --out site/data    test every model's assumptions: tails, breakpoints, kappa, fragility, worlds
  python -m buildout triage 1.2 8 40 --published --cost-bps 5 --turns 24   a quant's backtest Sharpe after costs, decay and luck
  python -m buildout erp --cash-yield 0.035 --growth 0.06 --rf 0.0513     Damodaran's implied equity risk premium
  python -m buildout dcf --revenue 100 --growth 0.25 --margin 0.30 --target 0.35   Damodaran's narrative-to-numbers DCF
  python -m buildout connect --out site/data    check every data source and credential (Databento, SEC, Yahoo, Stooq, FRED, Treasury, CFTC)
  python -m buildout market --out site/data     technical and fundamental analysis for the book (best available source per ticker)
  python -m buildout ta NVDA                    one ticker's technical read in the terminal
  python -m buildout fa NVDA                    one company's fundamentals from its filings (needs SEC_USER_AGENT)
  python -m buildout rl --out site/data         the reinforcement-learning sizing agent, judged out of sample
  python -m buildout positions robinhood.csv    a broker CSV export to private weights (never committed); pipe to analyze_positions
"""
from __future__ import annotations

import argparse
import json
import sys

from .config import default_config, load_config
from .pipeline import analyze, load_inputs, write_report


def research_line(out_dir) -> tuple:
    """The hedge line and its verdict from the research step's research.json, if that file is in the output folder."""
    from pathlib import Path
    p = Path(out_dir) / "research.json"
    try:
        h = json.loads(p.read_text())["hedge"]
        status = h.get("status", "ok" if h.get("line") is not None else "no_reliable_threshold")
        return (h.get("line"), status)
    except (OSError, KeyError, ValueError, TypeError):
        return (None, "unavailable")


Y10_ASSUMED = 5.13      # percent; used by the decision engine only when macro.json cannot supply the 10-year yield


def reality_inputs(out_dir) -> tuple[dict | None, dict | None]:
    """The two inputs the reality check takes from earlier steps of the same run (v0.58): the newest stock-bond
    correlation from research.json and the brain's monthly series from brain.json. Until now the daily command passed
    neither, so the daily reality.json left out "the correlation now" and the correlations in stocks' worst months,
    which the release snapshot had. A file that is missing or not in shape gives None, and that block is left out."""
    from pathlib import Path
    latest = series = None
    try:
        lt = json.loads((Path(out_dir) / "research.json").read_text())["hedge"]["latest"]
        if isinstance(lt.get("month"), str) and -1.0 <= float(lt["corr"]) <= 1.0:
            latest = {"month": lt["month"], "corr": float(lt["corr"]), "infl_avg": lt.get("infl_avg")}
    except (OSError, KeyError, ValueError, TypeError):
        pass
    try:
        sr = json.loads((Path(out_dir) / "brain.json").read_text())["series"]
        if isinstance(sr.get("cols"), list) and "eq" in sr["cols"] and isinstance(sr.get("z"), list) and len(sr["z"]) == len(sr["cols"]):
            series = sr
    except (OSError, KeyError, ValueError, TypeError):
        pass
    return latest, series


def decide_y10(out_dir) -> tuple[float, dict]:
    """The 10-year Treasury yield (percent) for the decision engine's "today" row, and where it came from (v0.47):
    macro.json's latest DGS10 with its date when the file is there and the value is a plausible yield; otherwise the
    constant above, labelled as assumed."""
    from pathlib import Path
    try:
        lat = json.loads((Path(out_dir) / "macro.json").read_text())["latest"]
        v = float(lat["DGS10"])
        if 0.0 < v < 25.0:
            return v, {"value": v, "source": "FRED DGS10 (macro.json)", "date": lat.get("DGS10_date"), "assumed": False}
        why = f"macro.json's DGS10 is {v}, not a plausible yield"
    except (OSError, KeyError, ValueError, TypeError) as exc:
        why = f"macro.json not usable ({type(exc).__name__})"
    return Y10_ASSUMED, {"value": Y10_ASSUMED, "source": f"assumed constant: {why}", "date": None, "assumed": True}


def _trade(a) -> None:
    import os
    from pathlib import Path as _P
    from . import broker as br, execution as ex, mandate as md, trader
    if a.paper and not a.state:
        a.state = str(ex.ROOT / "paper")
    if a.state:
        os.environ["BUILDOUT_TRADER_STATE"] = str(_P(a.state))
    if a.init:
        for p, tmpl in ((md.PRIVATE / "mandate.toml", md.template()), (br.PRIVATE / "broker.toml", br.broker_template())):
            if not p.exists():
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(tmpl)
                print("wrote", p)
            else:
                print("kept", p)
        return
    M = md.Mandate(mode="autonomous", broker="paper", max_order_usd=1e9, max_order_pct=1.0, max_equity_usd=1e9) if a.paper and not a.mandate else md.load(a.mandate)
    if a.approve or a.standing:
        print(json.dumps(trader.approve(a.approve or "standing", by=a.by, standing_minutes=a.standing), indent=1))
        return
    if a.status:
        print(json.dumps({"recommendation": trader.recommendation(M=M), "journal": trader.journal(10), "halted": ex.halted()}, indent=1, default=str))
        return
    P = ex.load_params()
    if a.paper:
        P.vix_share = 0.0
        P.variant = "unhedged"
        P.mode = "paper"
        b = br.PaperBroker(_P(os.environ["BUILDOUT_TRADER_STATE"]) / "paper_account.json", quote_fn=trader.paper_quote_fn(a.cache))
    elif M.broker == "paper":
        b = br.PaperBroker(quote_fn=trader.paper_quote_fn(a.cache))
    elif M.broker == "robinhood_mcp":
        b = br.MCPBroker()
    else:
        raise SystemExit("the assistant route runs through the MCP server's trading tools, not this command; see docs/TRADING.md")
    if a.loop:
        trader.loop(b, a.loop, M, P)
        return
    rep = trader.run_once(b, M, P, force_window=a.force_window or bool(a.paper))
    print(json.dumps({k: v for k, v in rep.items() if k not in ("authorization",)}, indent=1, default=str))
    if a.out:
        from .jsonout import write
        print("wrote", write(trader.paper_summary(os.environ["BUILDOUT_TRADER_STATE"]), a.out, "paper.json"))


SOFT_WAIT_MINUTES = 30        # how long the book step keeps trying for the newest session before sizing on the one before it


def _download_when_fresh(bk, cache, wait_minutes: float, pause: float = 300.0, sleep=None, clock=None):
    """bk.download, waiting for the mirror when the only thing wrong is that it has not been refreshed yet (v0.47).

    The mirror is rebuilt once a day at a time that moves. A run that starts before the rebuild gets a pull that ends a
    session short, or (v0.52) one whose newest row was written while that session was still trading; those are the
    validation failures worth waiting for. Anything else (a name behind the others, an unexplained jump, a
    disagreement with the second source on a whole session) raises at once, and so does a pull that is still short
    when the wait runs out."""
    import time as _time
    from pathlib import Path as _P
    sleep, clock = sleep or _time.sleep, clock or _time.monotonic
    t0 = clock()
    deadline = t0 + max(0.0, wait_minutes) * 60
    soft = t0 + min(max(0.0, wait_minutes), SOFT_WAIT_MINUTES) * 60
    while True:
        try:
            out = bk.download(cache)
            v = getattr(out, "validation", None) or {}
            # v0.54: a pull one closed session short is usable, but worth a short wait first: the direct source
            # that should have supplied the session often answers a few minutes later
            if not v.get("behind") or clock() >= soft:
                return out
            why = f"prices end {v.get('asof')}, one session short of {v.get('expected_asof')}: trying again for the newest session"
            until = soft
        except ValueError as exc:
            v = dict(bk.LAST_VALIDATION)
            behind = bool(v.get("asof") and v.get("expected_asof") and v["asof"] < v["expected_asof"])
            partial = (v.get("published") or {}).get("verdict") == "partial"      # v0.52: a newest row written before its session closed is not published yet either
            if not (behind or partial) or clock() >= deadline:
                raise
            why = (f"prices end {v['asof']}, the last completed session is {v['expected_asof']}" if behind else f"the {v['asof']} row is part of a session") + f": waiting ({exc})"
            until = deadline
        print(why[:300], flush=True)
        if cache:                               # the day's cache would answer the next try with the same short pull
            for f in _P(cache).glob("*.csv"):
                f.unlink(missing_ok=True)
            for n in ("cross_check.json", "pull.json"):
                (_P(cache) / n).unlink(missing_ok=True)
        sleep(min(pause, max(1.0, until - clock())))


def _whole_session(flagged: list, prices, live_path, bk, ledger, build=None) -> list:
    """For each flagged entry, the call the same engine makes on that session once the mirror holds all of it (v0.52):
    the size, the binding limit and the bond hedge, beside what was logged. Computed once, when the prices in hand
    run past the entry's date (a later rebuild rewrote that row) or end on it as a whole session, and then carried
    in live.json. Never raises: the live record does not wait on a footnote."""
    import json as _j
    import pandas as pd
    try:
        kept = {f["seq"]: f["whole"] for f in _j.loads(live_path.read_text()).get("flagged") or [] if isinstance(f.get("whole"), dict)}
    except (OSError, ValueError, AttributeError, KeyError, TypeError):
        kept = {}
    v = getattr(prices, "validation", None) or {}
    newest = v.get("asof")
    out = []
    for f in flagged:
        f = dict(f)
        day = f["data_asof"]
        if f["seq"] in kept:
            f["whole"] = kept[f["seq"]]
        elif newest and (newest > day or (newest == day and (v.get("published") or {}).get("verdict") == "whole")):
            try:
                cut = {}
                for k, df in prices.items():
                    d = pd.to_datetime(df.iloc[:, 0], errors="coerce")
                    cut[k] = df.loc[(d <= pd.Timestamp(day)).to_numpy()]
                o = (build or bk.build)(cut)
                f["whole"] = {"size": round(float(o["size"]), 4), "binding": o["binding"], **ledger.bond_call(o), "asof": o.get("asof"),
                              "computed_utc": pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%dT%H:%M:%SZ")}
            except Exception as exc:  # noqa: BLE001
                f["whole_error"] = f"{type(exc).__name__}: {exc}"[:200]
        out.append(f)
    return out


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="buildout")
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("demo")
    d.add_argument("--out", default="out")
    m = sub.add_parser("macro")
    m.add_argument("--out", default="out")
    m.add_argument("--csv", help="offline FRED-style CSV (date + series columns) instead of downloading")
    r = sub.add_parser("run")
    r.add_argument("--config", default="config.toml")
    r.add_argument("--out", default="out")
    c = sub.add_parser("cost")
    c.add_argument("--config", default="config.toml")
    x = sub.add_parser("capex")
    x.add_argument("tickers", nargs="+")
    x.add_argument("--ua", required=True, help='"Your Name your@email.com" (SEC requirement)')
    x.add_argument("--json", help="write the last 12 quarters per ticker to this JSON path")
    k = sub.add_parser("kalshi")
    k.add_argument("series")
    st = sub.add_parser("status")
    st.add_argument("--out", default="out")
    rs = sub.add_parser("research")
    rs.add_argument("--out", default="out")
    rs.add_argument("--data", help="folder with shiller.csv, cpi.csv, y10.csv, brent.csv, vix.csv, gold.csv instead of downloading")
    for name in ("brain", "buyside"):
        b = sub.add_parser(name)
        b.add_argument("--out", default="out")
        b.add_argument("--data", help="folder with the research CSVs instead of downloading")
    fd = sub.add_parser("feeds")
    fd.add_argument("--out", default="out")
    fd.add_argument("--config", default="feeds.toml")
    so = sub.add_parser("sources")
    so.add_argument("--out", default="out")
    so.add_argument("--feeds", default="feeds.toml")
    rz = sub.add_parser("reason")
    rz.add_argument("--out", default="out", help="folder with the other daily files; reason.json is written there")
    jn = sub.add_parser("journal")
    jn.add_argument("path", help="decision journal exported from the page (JSON)")
    en = sub.add_parser("engine")
    en.add_argument("--out", default="out")
    en.add_argument("--only", default=None, help="comma-separated engine names")
    en.add_argument("--list", action="store_true")
    en.add_argument("--jobs", type=int, default=None, help="engines run in parallel (default: CPUs, at most 8)")
    en.add_argument("--serial", action="store_true", help="run in this process, one at a time (debugging)")
    en.add_argument("--graph", action="store_true", help="print the dependency levels and exit")
    oo = sub.add_parser("ooda")
    oo.add_argument("--out", default="out")
    oo.add_argument("--config", default="config.toml")
    at = sub.add_parser("atlas")
    at.add_argument("--out", default="out")
    at.add_argument("--no-fred", action="store_true", help="GitHub mirrors only")
    lb = sub.add_parser("labs")
    lb.add_argument("--out", default="out")
    md = sub.add_parser("mind")
    md.add_argument("--out", default="out")
    th = sub.add_parser("think")
    th.add_argument("question")
    th.add_argument("--data", default=None, help="folder with mind.json (default: the shipped snapshot)")
    th.add_argument("--json", action="store_true", help="print the whole result as JSON (for editors and scripts)")
    for name in ("ml", "reality"):
        q = sub.add_parser(name)
        q.add_argument("--out", default="out")
    cn = sub.add_parser("connect")
    cn.add_argument("--out", default=None)
    mk = sub.add_parser("market")
    mk.add_argument("--out", default="out")
    mk.add_argument("--tickers", default=None, help="comma list; default the model book, the market and the hedges")
    mk.add_argument("--no-fundamentals", action="store_true")
    for name in ("ta", "fa"):
        q = sub.add_parser(name)
        q.add_argument("ticker")
    dr = sub.add_parser("doctor", help="check the installation, the knowledge, the bond lab, the page and the cache")
    dr.add_argument("--net", action="store_true", help="also test which data sources answer")
    dr.add_argument("--json", action="store_true")
    bn = sub.add_parser("bench", help="time the hot paths (mind, bonds, engine, the page's mind)")
    bn.add_argument("--no-engine", action="store_true")
    bn.add_argument("--out", default=None)
    ca = sub.add_parser("cache", help="the result cache: info, prune or clear")
    ca.add_argument("action", choices=["info", "prune", "clear"], nargs="?", default="info")
    ca.add_argument("--max-mb", type=int, default=2048)
    bd = sub.add_parser("bonds", help="every Treasury ETF repriced at the 10-year and 30-year yields you set")
    bd.add_argument("--y10", type=float, default=None, help="10-year yield in percent, e.g. 4")
    bd.add_argument("--y30", type=float, default=None, help="30-year yield in percent; default moves with the 10-year")
    bd.add_argument("--front", choices=["parallel", "anchored"], default="parallel")
    bd.add_argument("--live", action="store_true", help="today's curve from Treasury instead of the checked snapshot")
    bd.add_argument("--out", default=None, help="also write bonds.json (the full lab) here")
    hs = sub.add_parser("history", help="a month, a year, an episode or 'now' from the chronicle")
    hs.add_argument("query")
    rlp = sub.add_parser("rl")
    rlp.add_argument("--out", default="out")
    drl = sub.add_parser("deeprl", help="v0.41: the deep RL sizer, trained inside a learned market model and walked forward from 1940")
    tr = sub.add_parser("trader", help="v0.42: the trader: the model's recommendation as orders, under a written mandate (paper by default); `trade` keeps v0.39's ticket tools")
    tr.add_argument("--once", action="store_true", help="one pass")
    tr.add_argument("--loop", type=int, metavar="MINUTES", help="a pass every N minutes until private/HALT or Ctrl-C")
    tr.add_argument("--paper", action="store_true", help="the public paper bot: state in paper/, quotes from the price mirror")
    tr.add_argument("--state", help="state folder (default private/, or paper/ with --paper)")
    tr.add_argument("--mandate", help="mandate file (default private/mandate.toml)")
    tr.add_argument("--approve", metavar="TICKET", help="approve a staged ticket, then exit")
    tr.add_argument("--standing", type=int, metavar="MINUTES", help="supervised: a standing approval for the next N minutes")
    tr.add_argument("--by", default="", help="who approves")
    tr.add_argument("--init", action="store_true", help="write private/mandate.toml and private/broker.toml templates")
    tr.add_argument("--status", action="store_true", help="the recommendation, the mandate, the journal's tail")
    tr.add_argument("--force-window", action="store_true", help="ignore the trading window (rehearsals)")
    tr.add_argument("--out", help="also write <out>/paper.json (the public paper record)")
    tr.add_argument("--cache", default=".cache/book", help="price cache for paper quotes")
    bp = sub.add_parser("broker", help="v0.42: Robinhood's Trading MCP: probe its tools, sign in")
    bp.add_argument("action", choices=["probe", "login", "init", "orders", "resolve"])
    bp.add_argument("client_id", nargs="?", help="resolve: the client id of an unknown order")
    bp.add_argument("--order-id", help="resolve: it was placed; this is Robinhood's order id")
    bp.add_argument("--not-sent", action="store_true", help="resolve: it never reached Robinhood")
    drl.add_argument("--out", default="out")
    drl.add_argument("--quick", action="store_true", help="a tenth of the training, for a smoke test")
    bo = sub.add_parser("board", help="the mind's verdict on every claim it weighs, thought about at once as one matrix")
    bo.add_argument("--json", action="store_true")
    rel = sub.add_parser("related", help="nodes nearest a node in the mind's 64-number spectral map")
    rel.add_argument("node", help="a node id such as c:kalman, or a name")
    gmp = sub.add_parser("geometry", help="the shape of the market: covariance geometry, random matrices, topology, transport, paths, long memory, each claim tested")
    gmp.add_argument("--out", default="out")
    prm = sub.add_parser("parameters", help="Theta: every matrix the engine learns, its shape, the algorithm that shaped it, its objective, data, refit schedule and the desks it feeds")
    prm.add_argument("--data", default="out", help="a run folder with the engines' JSON outputs; shapes come from the modules' constants where a file is missing")
    prm.add_argument("--json", action="store_true")
    rsp = sub.add_parser("reasoning", help="v0.25: deduction with proofs, induction walked forward, abduction, invented concepts, and the legends' rules tested since 1871")
    rsp.add_argument("--out", default="out")
    rsp.add_argument("--quick", action="store_true", help="skip the decade-by-decade rediscovery")
    flp = sub.add_parser("filings", help="v0.28: SEC insider data sets and XBRL company facts across every stock ever in the S&P 500, tested for what the market has not priced")
    flp.add_argument("--ua", required=True, help="SEC contact, e.g. 'Jane Doe jane@example.com'")
    flp.add_argument("--out", default="out")
    flp.add_argument("--cache", default=".cache/filings")
    flp.add_argument("--start", default="2006q1", help="first quarter of insider data")
    flp.add_argument("--limit", type=int, default=None, help="only the first N tickers (a quick trial)")
    flp.add_argument("--perms", type=int, default=None)
    flp.add_argument("--text", action="store_true", help="also download every 10-K and test year-over-year text similarity (several GB)")
    fup = sub.add_parser("futures", help="v0.29: carry, trend, basis momentum and hedgers' positioning across liquid CME futures, tested after costs, and the book's Treasury hedge")
    fup.add_argument("--source", choices=["pysystemtrade", "databento"], default="pysystemtrade",
                     help="pysystemtrade: the published long record to March 2024, no key; databento: 2010 to now (DATABENTO_API_KEY)")
    fup.add_argument("--out", default="out")
    fup.add_argument("--cache", default=".cache/futures")
    fup.add_argument("--start", default="2010-06-06", help="first day of Databento bars")
    fup.add_argument("--max-cost", type=float, default=5.0, help="refuse a Databento pull estimated above this many dollars")
    fup.add_argument("--no-cot", action="store_true", help="skip the CFTC positions")
    fup.add_argument("--fakes", type=int, default=None)
    bkp = sub.add_parser("book", help="v0.30: the book on its names' own daily prices: exposures, risk, tail, the size each limit allows, hedges tested out of sample, stress, liquidity")
    bkp.add_argument("--out", default="out")
    bkp.add_argument("--cache", default=".cache/book")
    bkp.add_argument("--wait-minutes", type=float, default=0.0,
                     help="v0.47: when the price mirror has not reached the last completed session yet, try again every five minutes for this long before failing")
    lgp = sub.add_parser("ledger", help="v0.38: the append-only, hash-chained call ledger: append | verify | show")
    lgp.add_argument("action", nargs="?", default="verify")
    lgp.add_argument("--book", default=None)
    tkp = sub.add_parser("track", help="v0.38: the track record: walk-forward with costs, point-in-time universe, the hedge by regime, the weeks")
    tkp.add_argument("--no-cadence", action="store_true", help="v0.53: skip the daily-cadence record (the rule sized at every close; about ten minutes on four cores)")
    tkp.add_argument("--out", default="out")
    tkp.add_argument("--cache", default=".cache/book")
    lvp = sub.add_parser("live", help="v0.40: mark the ledger's calls to market and write live.json (the live paper record)")
    lvp.add_argument("--out", default="site/data")
    lvp.add_argument("--cache", default=".cache/book")
    trp = sub.add_parser("trade", help="v0.39: the call as an order ticket for a Robinhood Agentic account (never placed here); see docs/TRADING.md")
    trp.add_argument("action", choices=["plan", "status", "halt", "resume", "paper-fill", "fills"])
    trp.add_argument("--account", default=None, help="JSON file: {equity, cash, account_type, positions:[{symbol, quantity}]}")
    trp.add_argument("--quotes", default=None, help="JSON file: {SYMBOL: {bid, ask, last}}")
    trp.add_argument("--variant", default=None, choices=["unhedged", "hedged"])
    trp.add_argument("--vix-share", type=float, default=None)
    trp.add_argument("--ticket", default=None)
    trp.add_argument("--fills", default=None, help="JSON file: [{symbol, side, quantity, price, order_id}]")
    vlp = sub.add_parser("validate", help="v0.38: validate every price frame the book pulls (missing bars, splits, duplicates, staleness)")
    vlp.add_argument("--cache", default=".cache/book")
    vlp.add_argument("--json", default=None)
    rpp = sub.add_parser("reproduce", help="v0.38: recompute any day's call from data through that date and check it against the ledger")
    rpp.add_argument("--date", required=True)
    rpp.add_argument("--cache", default=".cache/book")
    pcp = sub.add_parser("credit", help="v0.34: the private credit lens, Blue Owl at the centre: queues, marks, income quality, the sector's default rate, the scorecard and the book's exposure")
    pcp.add_argument("--out", default="out")
    pcp.add_argument("--part", default="summary")
    ncp = sub.add_parser("nowcast", help="v0.27: early-published facts (TSMC monthly revenue, hyperscaler capex, peers) against the book's next quarterly reports, and whether the market had priced them")
    ncp.add_argument("--out", default="out")
    ncp.add_argument("--quick", action="store_true")
    edp = sub.add_parser("edges", help="v0.26: the edge lab: tens of thousands of candidate edges from market and unusual data across world markets, the gauntlet, the placebos, the survivors and the edge book")
    edp.add_argument("--out", default="out")
    edp.add_argument("--quick", action="store_true")
    vfp = sub.add_parser("verify", help="v0.25: the engine's forecast scored like a weather forecast, its tail backtested like an actuarial reserve, ruin, and each borrowed upgrade tested")
    vfp.add_argument("--out", default="out")
    pfp = sub.add_parser("portfolio", help="the portfolio engine: stocks, Treasuries, gold and cash from regimes, a learner over policies, ten simulated years")
    pfp.add_argument("--out", default="out")
    pfp.add_argument("--quick", action="store_true")
    dc = sub.add_parser("decide", help="the decision engine: data, features, models, inference, decision, walked forward from 1940")
    dc.add_argument("--out", default="out")
    dc.add_argument("--quick", action="store_true", help="coarser refits, for a fast look")
    dc.add_argument("--json", action="store_true")
    ps = sub.add_parser("positions")
    ps.add_argument("csv")
    ps.add_argument("--write", default=None, help="write the weights as JSON here (keep it out of git)")
    tr = sub.add_parser("triage")
    tr.add_argument("sharpe", type=float)
    tr.add_argument("years", type=float)
    tr.add_argument("trials", type=int, nargs="?", default=1)
    tr.add_argument("--published", action="store_true")
    tr.add_argument("--cost-bps", type=float, default=0.0)
    tr.add_argument("--turns", type=float, default=0.0)
    tr.add_argument("--vol", type=float, default=0.15)
    tr.add_argument("--skew", type=float, default=0.0)
    tr.add_argument("--kurt", type=float, default=3.0)
    tr.add_argument("--periods", type=int, default=12)
    er = sub.add_parser("erp")
    er.add_argument("--level", type=float, default=100.0)
    er.add_argument("--cash-yield", type=float, required=True)
    er.add_argument("--growth", type=float, required=True)
    er.add_argument("--rf", type=float, default=0.0513)
    dc = sub.add_parser("dcf")
    dc.add_argument("--revenue", type=float, required=True)
    dc.add_argument("--growth", type=float, required=True)
    dc.add_argument("--margin", type=float, required=True)
    dc.add_argument("--target", type=float, required=True)
    dc.add_argument("--years-to-target", type=int, default=5)
    dc.add_argument("--sales-to-capital", type=float, default=1.5)
    dc.add_argument("--wacc", type=float, default=0.10)
    dc.add_argument("--wacc-mature", type=float, default=0.085)
    dc.add_argument("--rf", type=float, default=0.0513)
    dc.add_argument("--p-fail", type=float, default=0.0)
    dc.add_argument("--shares", type=float, default=1.0)
    dc.add_argument("--debt", type=float, default=0.0)
    dc.add_argument("--cash", type=float, default=0.0)
    mc = sub.add_parser("mcp")
    mc.add_argument("--data", default=None, help="folder with the engine's JSON outputs")
    mc.add_argument("--config", default=None, help="model config; config.private.toml is refused")
    a = ap.parse_args(argv)

    if a.cmd == "engine":
        from .engine import REGISTRY, run as run_engines
        if a.list:
            for e in REGISTRY:
                print(f"{e.name:10s} {'offline' if e.offline else 'network'}  reads {', '.join(e.reads) or '-'}  writes {', '.join(e.writes)}  ({e.does})")
            return
        if a.graph:
            from .core.runner import levels
            from .engine import tasks
            for i, lvl in enumerate(levels(tasks())):
                print(f"level {i}: {', '.join(lvl)}")
            return
        m = run_engines(a.out, a.only.split(",") if a.only else None, jobs=1 if a.serial else a.jobs, isolate=not a.serial)
        for r in m["engines"]:
            note = " (kept last good)" if r.get("kept_last_good") else ""
            print(f"{r['name']:10s} {r['status']:9s} {r.get('seconds', '')}  {r.get('error', '')}{note}")
        rn = m["runner"]
        print(f"{m['ok']} ok, {m['failed']} failed; {rn['wall_seconds']}s wall for {rn['serial_seconds']}s of work on {rn['jobs']} workers ({rn['speedup']}x)")
        if m["failed"]:        # v0.47: a failed, timed-out or rejected engine fails the command; before, it kept yesterday's file and exited 0
            bad = ", ".join(r["name"] for r in m["engines"] if r["status"] in ("failed", "timeout", "rejected"))
            raise SystemExit(f"{m['failed']} engine(s) did not finish: {bad} (their last good files are kept and marked in engines.json)")
        return
    if a.cmd == "ooda":
        from .jsonout import write
        from .ooda import build as build_ooda
        print("wrote", write(build_ooda(a.out, a.config), a.out, "ooda.json"))
        return
    if a.cmd == "labs":
        from . import labs, mind
        from .jsonout import write
        K = {k["id"]: k for k in mind.load_knowledge()}
        L = labs.build(labs.download(), cape_now=(K.get("val-cape-2026-10-20") or {}).get("value"))
        L["findings"] = labs.summary(L)
        print("wrote", write(labs.public(L), a.out, "labs.json"))
        for f in L["findings"]:
            print(" ", f)
        return
    if a.cmd == "mind":
        from . import mind
        from .jsonout import write
        G = mind.build_from_dir(a.out)
        print("wrote", write(G, a.out, "mind.json"), f"({len(G['nodes'])} nodes, {len(G['edges'])} links, {len(G['signals'])} signals)")
        return
    if a.cmd == "think":
        from pathlib import Path
        from . import mind, voices
        p = Path(a.data) / "mind.json" if a.data else mind.ASSETS / "mind.json"
        r = mind.Mind(json.loads(p.read_text()), voices.Library(voices.load())).think(a.question)
        if a.json:
            print(json.dumps(r, indent=1, default=str))
            return
        if r.get("bonds"):
            b = r["bonds"]
            print(f"bonds at a 10-year of {b['y10']:.2%} and a 30-year of {b['y30']:.2%}:")
            for x in b["rows"]:
                print(f"  {x['t']:5s} {x['change']:+7.1%} now  {x['total']:+7.1%} over 12 months" + (f"  ${x['price0']:.2f} -> ${x['price']:.2f}" if x.get("price") else ""))
            if b.get("stocks"):
                print(f"  stocks, the rate channel alone: about {b['stocks']['move']:+.1%}")
        if r.get("history"):
            hh = r["history"]
            print(f"{hh['name']}: {hh['text']}")
            for x in hh["related"][:8]:
                print(f"  [{x['type']}] {x['name']}" + (f": next 12 months {x['ret_next']:+.0%}" if x.get("ret_next") is not None else ""))
        if not r["found"]:
            if not (r.get("bonds") or r.get("history")):
                print(r["note"])
            return
        if r.get("define"):
            d = r["define"]
            print(f"{d['name']}: {d['text']}" + (f"  [{d['formula']}]" if d.get("formula") else ""))
        w = r.get("whatif")
        if w and w.get("found"):
            print(f"what-if: \"{w['claim']}\" set to {w['p_fixed']:.0%}")
            t = w.get("target")
            if t and t["axis"] == "book":
                print(f"  the model book's average lean: {t['lean0']:+.2f} -> {t['lean1']:+.2f}")
                for x in t["rows"]:
                    print(f"    {x['title']}: {x['d'] * 100:+.1f} points for the book")
            elif t:
                print(f"  {t['title']}: bull case {t['p0']:.0%} -> {t['p1']:.0%}")
            for x in w["effects"][:5]:
                print(f"  {x['title']}: {x['p0']:.0%} -> {x['p1']:.0%}")
        print(f"{r['axis_title']}: \"{r['claim']}\" {r['p']:.0%} (range {r['range'][0]:.0%} to {r['range'][1]:.0%}, {r['n_signals']} signals)")
        for x in r["pros"]:
            print(f"  + {x['c']:+.3f}  {x['text']}")
        for x in r["cons"]:
            print(f"  - {x['c']:+.3f}  {x['text']}")
        if r["hinge"]:
            print(f"  hinge: {r['hinge']['text']}")
        for c in r["chains"]:
            print("  chain:", " -> ".join(c["names"]))
        print("  decision:", r["decision"]["text"])
        return
    if a.cmd in ("ml", "reality"):
        from pathlib import Path
        from . import assumptions, labs, ml, mind
        from .jsonout import write
        K = {k["id"]: k for k in mind.load_knowledge()}
        cape = (K.get("val-cape-2026-10-20") or {}).get("value")
        dl = labs.download()
        mlo = ml.build(dl, cape_now=cape, y10_now=decide_y10(a.out)[0])      # v0.47: the 10-year from the run's macro.json, not a typed constant
        mlo["findings"] = ml.summary(mlo)
        if a.cmd == "ml":
            print("wrote", write(mlo, a.out, "ml.json"))
            for f in mlo["findings"]:
                print(" ", f)
            return
        lp = Path(a.out) / "labs.json"
        L = json.loads(lp.read_text()) if lp.exists() else None
        latest, series = reality_inputs(a.out)                  # v0.58: from research.json and brain.json, written earlier in the run
        o = assumptions.build(dl, L, mlo, latest, series)
        o["findings"] = assumptions.summary(o)
        print("wrote", write(o, a.out, "reality.json"))
        for f in o["findings"]:
            print(" ", f)
        return
    if a.cmd == "connect":
        from . import datahub
        rows = datahub.check()
        for r in rows:
            cred = "" if r["credential"] is None else ("key set" if r["credential"] else "no key")
            print(f"{r['source']:10s} {'ok ' if r['ok'] else 'NO '} {cred:8s} {str(r['ms'] or ''):>6s}ms  {r['what']}  {r['note']}")
        if a.out:
            from .jsonout import write
            _dt = __import__("datetime")       # v0.47: utcnow() is deprecated; the same "YYYY-MM-DDTHH:MM:SSZ" string from an aware clock
            print("wrote", write({"checked": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "sources": rows}, a.out, "connections.json"))
        return
    if a.cmd == "market":
        from . import datahub
        cfg = load_config("config.toml") if __import__("pathlib").Path("config.toml").exists() else default_config()
        book = list(getattr(cfg.universe, "book", {}) or {}) or list(cfg.universe.ai_factor)
        tickers = a.tickers.split(",") if a.tickers else sorted(set(book + [cfg.universe.market] + list(cfg.universe.hedges) + ["SPY", "GLD"]))
        print(datahub.market(a.out, tickers, bench=cfg.universe.market, fundamentals=not a.no_fundamentals))
        return
    if a.cmd == "ta":
        from . import datahub, technicals
        df, src, errs = datahub.ohlcv(a.ticker)
        if df.empty:
            print("no data:", errs)
            return
        b, _, _ = datahub.ohlcv("QQQ")
        r = technicals.analyze(df, a.ticker, b["close"] if not b.empty else None)
        print(f"{a.ticker} from {src}, {r['bars']} bars to {r['date']}")
        for line in technicals.text(r):
            print(" ", line)
        for k, v in r["studies"].items():
            if v.get("t") is not None:
                print(f"  {k:14s} now {r['signals_now'][k]!s:>4s}  t {v['t']:+.2f}  BH {v.get('bh', 1):.3f}  weight {r['weights'][k]:.2f}")
        return
    if a.cmd == "fa":
        from . import datahub, statements
        r = statements.analyze(datahub.companyfacts(a.ticker), a.ticker)
        if not r["ok"]:
            print(r["note"])
            return
        last = r["ratios"][-1]
        print(f"{a.ticker} fiscal year to {r['fiscal_year_end']}")
        for k in ("revenue_growth", "gross_margin", "op_margin", "fcf_margin", "roic", "cash_conversion", "accruals", "capex_to_da", "sbc_share_of_cfo", "net_debt_to_ebitda", "rule_of_40"):
            if last.get(k) is not None:
                print(f"  {k:20s} {last[k]:+.3f}")
        for line in r["flags"]:
            print(" ", line)
        return
    if a.cmd == "doctor":
        from .core import doctor
        rows = doctor.run(net=a.net)
        if a.json:
            print(json.dumps([{"status": s, "check": n, "detail": d} for s, n, d in rows], indent=1))
        else:
            for st, n, d in rows:
                print(f"{st:4s}  {n:38s} {d}")
            nf, nw = sum(r[0] == "FAIL" for r in rows), sum(r[0] == "warn" for r in rows)
            print(f"\n{len(rows) - nf - nw} ok, {nw} warnings, {nf} failures")
        raise SystemExit(1 if any(r[0] == "FAIL" for r in rows) else 0)
    if a.cmd == "bench":
        from .core import bench
        r = bench.run(skip_engine=a.no_engine)
        for part, vals in r.items():
            print(part.ljust(7), "  ".join(f"{k} {v}" for k, v in vals.items()))
        if a.out:
            from .jsonout import write
            print("wrote", write({"bench": r}, a.out, "bench.json"))
        return
    if a.cmd == "cache":
        from .core import cache
        if a.action == "clear":
            print("removed", cache.clear(), "entries")
        elif a.action == "prune":
            print(cache.prune(a.max_mb << 20))
        else:
            print(json.dumps(cache.info(), indent=1))
        return
    if a.cmd == "bonds":
        from . import bondlab, mind as mnd
        curve, facts, meta = bondlab.from_knowledge(mnd.load_knowledge())
        if a.live:
            from . import datahub
            try:
                d = datahub.treasury_curve()
                curve, meta = {**curve, **bondlab.from_treasury(d)}, {"as_of": bondlab.iso_date(d.get("date")) or d.get("date"), "source": "US Treasury (live)"}
            except Exception as e:  # noqa: BLE001
                print("live curve unavailable:", e)
            # v0.61: the day's fund closes beside the day's curve, so a fund is repriced from where it is, not from October
            meta["fund_prices"] = bondlab.live_prices(facts)
            print(f"fund closes: {meta['fund_prices']['answered']} of {meta['fund_prices']['asked']} ({meta['fund_prices']['sources']}), newest {meta['fund_prices']['as_of']}")
        if a.y10 is None and a.y30 is None:
            cases = [("both 4%", 0.04, 0.04), ("both 5%", 0.05, 0.05), ("both 6%", 0.06, 0.06)]
        else:
            y10 = a.y10 / 100 if a.y10 is not None else curve["10y"] + (a.y30 / 100 - curve["30y"])
            y30 = a.y30 / 100 if a.y30 is not None else curve["30y"] + (y10 - curve["10y"])
            cases = [(f"10-year {y10:.2%}, 30-year {y30:.2%}", y10, y30)]
        print(f"curve {meta.get('as_of')} ({meta.get('source')}): 10-year {curve['10y']:.2%}, 30-year {curve['30y']:.2%}")
        for lab, y10, y30 in cases:
            r = bondlab.answer(y10, y30, a.front, curve, facts)
            print(f"\n{lab}")
            for t, f in r["funds"].items():
                px = f"${f['price_now']:.2f} -> ${f['price_at']:.2f}" if f.get("price_now") else ""
                print(f"  {t:5s} dur {f['duration']:5.2f}  {f['change']:+7.1%} now  {f['total']:+7.1%} 12m with income  {px}")
        if a.out:
            from . import labs
            from .jsonout import write
            o = bondlab.build(curve, facts, labs.shiller(labs.download()))
            o["facts"], o["curve_meta"] = facts, meta
            print("wrote", write(o, a.out, "bonds.json"))
        return
    if a.cmd == "history":
        import json as _json
        from . import mind as mnd
        G = _json.loads((mnd.ASSETS / "mind.json").read_text())
        h = mnd.Mind(G).history(a.query)
        if not h:
            print("nothing in the chronicle matches; name a month (March 2009), a year (1974), an episode (black monday) or 'months like now'")
            return
        print(h["name"], "\n ", h["text"])
        for r in h["related"]:
            print(f"  [{r['type']}] {r['name']}" + (f": next 12 months {r['ret_next']:+.0%}" if r.get("ret_next") is not None else ""))
        return
    if a.cmd in ("board", "related"):
        import time as _time
        from . import mind as mnd, voices
        G = json.loads((mnd.ASSETS / "mind.json").read_text())
        M = mnd.Mind(G, voices.Library(voices.load()))
        if a.cmd == "board":
            t0 = _time.perf_counter()
            B = M.board()
            if a.json:
                print(json.dumps(B, indent=1))
                return
            print(f"{len(B)} claims, thought about at once in {(_time.perf_counter() - t0) * 1000:.0f} ms")
            for r in B:
                print(f"  {r['p_bull']:4.0%}  {r['claim']}  ({r['lo']:.0%} to {r['hi']:.0%}, {r['n']} signals)")
            return
        nid = a.node if a.node in M.idx else next((n["id"] for n in M.nodes if n["n"].lower() == a.node.lower()), None)
        if nid is None:
            print("no such node; try an id like c:kalman or a concept's name")
            return
        for r in M.related(nid, 12):
            print(f"  {r['similarity']:.3f}  {r['name']}  [{r['kind']}]")
        return
    if a.cmd == "parameters":
        from . import parameters
        o = parameters.build(**parameters.load_outputs(a.data))
        print(json.dumps(o, indent=1) if a.json else parameters.table(o))
        return
    if a.cmd == "reasoning":
        from pathlib import Path as _P
        from . import atlas, labs, reason
        from .jsonout import write
        adl = atlas.download(fred=False)
        rules = _P(__file__).resolve().parent / "assets" / "rules25.json"
        o = reason.build(labs.shiller(labs.download()), adl["raw"], rules_paths=[str(rules)] if rules.exists() else (), do_rolling=not a.quick)
        path = write(o, a.out, "reason.json")
        for f in o["findings"]:
            print(" ", f)
        print("wrote", path)
        return
    if a.cmd == "filings":
        import pickle as _pk
        from pathlib import Path as _P
        from . import filings as fl
        from .jsonout import write
        if "@" not in (a.ua or ""):                    # v0.33: say exactly what is wrong, in GitHub's error format
            print("::error::SEC_USER_AGENT must be a name and an email, e.g. 'Your Name you@example.com'; "
                  f"it is set to {len(a.ua or '')} characters with no @ in them. Set it under Settings > Secrets and variables > Actions, as a variable or a secret named SEC_USER_AGENT.")
            raise SystemExit(1)
        try:
            data = fl.collect(a.ua, a.cache, a.start, limit=a.limit, text=a.text)
        except RuntimeError as exc:
            msg = str(exc)
            hint = (" The SEC refused this machine (HTTP 403): it blocks requests whose User-Agent lacks a real name and email, "
                    "and sometimes whole cloud address ranges; check SEC_USER_AGENT, or run the engine on your own computer.") if "403" in msg else ""
            print(f"::error::Filings download failed: {msg[:300]}.{hint}")
            raise SystemExit(1)
        _P(a.cache).mkdir(parents=True, exist_ok=True)
        (_P(a.cache) / "inputs.pkl").write_bytes(_pk.dumps(data))      # the run's inputs stay in the cache, never in git
        o = fl.build(data["members"], data["cik_of"], data["ticker_of"], data["tx"], data["facts"], data["px"], text=data.get("text"),
                     n_perm=a.perms or fl.N_PERM, meta=data["meta"], splits=data.get("splits"))
        path = write(o, a.out, "filings.json")
        for f in o["findings"]:
            print(" ", f)
        print("wrote", path)
        return
    if a.cmd == "book":
        from . import book as bk
        from .jsonout import write
        from . import sensitivity
        prices = _download_when_fresh(bk, a.cache, a.wait_minutes)
        o = bk.build(prices, meta={"source": "mirror download"})
        o["findings"] = bk.summary(o)
        sensitivity.attach(o, prices)                    # v0.44: the size under other models and settings; never blocks the call
        path = write(o, a.out, "book.json")
        for f in o["findings"]:
            print(" ", f)
        print("wrote", path)
        return
    if a.cmd == "ledger":
        from . import ledger
        raise SystemExit(ledger.main([a.action] + (["--book", a.book] if a.book else [])))
    if a.cmd == "track":
        from . import book as bk, ledger, track
        from .jsonout import write
        # v0.47: every candidate, not only today's book. Before, this command pulled the nine names of the book, so
        # the "point-in-time" universe was ranked among today's survivors and the record read better than it is (holding:
        # a worst drawdown of 44%, not 52%). The published snapshot was built from all sixteen and was not affected.
        universe = {**bk.BOOK, **{t.upper(): 0.0 for t in track.CANDIDATES}}
        o = bk._clean(track.build(bk.download(a.cache, book=universe), bk.treasury(), None, ledger.read(), cadence=not a.no_cadence))
        print("wrote", write(o, a.out, "track.json"))
        return
    if a.cmd == "live":
        from pathlib import Path as _P
        from . import book as bk, jsonout, ledger, track
        v = ledger.verify(ledger.PATH)
        if not v["ok"]:
            raise SystemExit(f"the ledger fails verification: {v['problems'][:2]}")
        # v0.47: verify() passes a chain that was rewritten and rehashed, or cut short. The live.json this run is
        # about to replace recorded yesterday's head; if today's chain no longer contains it, history changed
        # after it was published, and the run stops before it overwrites the evidence.
        broken = ledger.continuity(_P(a.out) / "live.json", ledger.PATH)
        if broken:
            raise SystemExit(f"refusing to write live.json: {broken}. The file in {a.out} is left as it was; compare ledger/calls.jsonl with git's history.")
        rows, prices = ledger.read(ledger.PATH), bk.download(a.cache)
        L = track.live_record(rows, prices, bk.treasury())
        fl = ledger.flagged(rows)
        if fl:                                           # v0.52: entries sized on part of a session, and what the whole session gives
            L["flagged"] = _whole_session(fl, prices, _P(a.out) / "live.json", bk, ledger)
        L["ledger"] = {"ok": True, "entries": v["entries"], "head": v.get("head")}
        L["ledger_head"], L["ledger_entries"] = v.get("head"), v["entries"]
        p = jsonout.write(L, a.out, "live.json")
        print(f"{p}: {L['calls']} calls, {L['marked_days']} days marked" + (f", {L['total']:+.2%} unhedged, {L['total_hedged']:+.2%} hedged" if L.get("marked_days") else ""))
        return
    if a.cmd == "trade":
        import json as _j
        from pathlib import Path as _P
        from . import execution as ex
        if a.action == "status":
            print(_j.dumps(ex.status(), indent=1, default=str)); return
        if a.action == "halt":
            ex.PRIVATE.mkdir(parents=True, exist_ok=True); (ex.PRIVATE / "HALT").write_text("halted from the command line\n"); print("halted: private/HALT"); return
        if a.action == "resume":
            (ex.PRIVATE / "HALT").unlink(missing_ok=True); print("resumed"); return
        need = {"plan": ("quotes",), "paper-fill": ("ticket",), "fills": ("ticket", "fills")}.get(a.action, ())
        if [n for n in need if not getattr(a, n)]:
            raise SystemExit(f"trade {a.action} needs " + " and ".join(f"--{n}" for n in need))
        if a.action == "paper-fill":
            print(_j.dumps(ex.paper_fill(a.ticket), indent=1, default=str)); return
        if a.action == "fills":
            print(_j.dumps(ex.record_fills(a.ticket, _j.loads(_P(a.fills).read_text())), indent=1)); return
        P = ex.load_params()
        if a.variant:
            P.variant = a.variant
        if a.vix_share is not None:
            P.vix_share = a.vix_share
        acct = _j.loads(_P(a.account).read_text()) if a.account else {**ex.paper_account(), "account_type": "agentic (paper)"}
        t = ex.plan(acct, _j.loads(_P(a.quotes).read_text()), P=P)
        print(f"{t['id']}  mode {t['mode']}  checks {'pass' if t['all_checks_pass'] else 'FAIL'}  execute {t['execute']}")
        for o in t["orders"]:
            print(f"  {o['seq']:>2} {o['side']:<4} {o['quantity']:>10g} {o['symbol']:<6} limit {o['limit_price']:>10.2f}  ${o['notional']:>11,.2f}  {o['reason']}")
        for c in t["checks"]:
            print(f"  [{'ok' if c['pass'] else 'FAIL'}] {c['check']}" + ("" if c["pass"] else f": {c['value']}"))
        raise SystemExit(0 if t["all_checks_pass"] else 1)
    if a.cmd == "validate":
        from . import book as bk
        from .data import validate as vd
        rep = vd.validate_all(bk.download(a.cache, validate=False))
        for r in rep["results"]:
            print(vd.line(r))
        print(f"{rep['n']} frames, {len(rep['failed'])} failed, {rep['warnings']} warnings")
        if a.json:
            from pathlib import Path
            import json as _j
            Path(a.json).write_text(_j.dumps(rep, indent=1, default=vd._default))
        raise SystemExit(0 if rep["ok"] else 1)
    if a.cmd == "reproduce":
        from . import book as bk, ledger
        import pandas as pd
        prices = bk.download(a.cache)
        cut = pd.Timestamp(a.date)
        trimmed = {k: v[pd.to_datetime(v["date"]) <= cut] for k, v in prices.items()}
        ust = bk.treasury()
        o = bk.build(trimmed, ust.loc[:cut])
        logged = [e for e in ledger.read() if e["data_asof"] == str(o["asof"])]
        print(f"data through {o['asof']}: size {o['size']:.4f} ({o['binding']})")
        if logged:
            e = logged[-1]
            same = abs(e["call"]["size"] - round(float(o["size"]), 4)) < 5e-4 and e["call"]["binding"] == o["binding"]
            print(f"ledger entry {e['seq']} (written {e['ts_utc']}): size {e['call']['size']:.4f} ({e['call']['binding']}): {'REPRODUCED' if same else 'DIFFERS'}")
            raise SystemExit(0 if same else 1)
        print("no ledger entry for that data date")
        return
    if a.cmd == "credit":
        from . import private_credit as pc
        from .jsonout import write
        o = pc.report()
        o["findings"] = pc.summary(o)
        path = write(o, a.out, "private_credit.json")
        if a.part == "summary":
            for f in o["findings"]:
                print(" ", f)
            for r in o["scorecard"]:
                v = r["value"]
                print(f"  [{r['grade']:5s}] {r['label']}: {v:.1%}" if r["unit"] == "pct" else f"  [{r['grade']:5s}] {r['label']}: {v:.2f}")
        else:
            print(json.dumps(o.get(a.part), indent=1, default=str))
        print("wrote", path)
        return
    if a.cmd == "futures":
        from . import futures as fu
        from .jsonout import write
        if a.source == "databento":
            frames, failed = fu.databento_frames(a.start, max_cost_usd=a.max_cost)
        else:
            frames, failed = fu.carver_download(a.cache)
        cot, checked = (None, {"skipped": True}) if a.no_cot else fu.cot_download()
        o = fu.build(frames, cot if cot is not None and len(cot) else None, n_fake=a.fakes if a.fakes is not None else fu.N_FAKE,
                     meta={"source": a.source, "failed": failed, "cot": checked})
        path = write(o, a.out, "futures.json" if a.source == "databento" else "futures_pysystemtrade.json")
        for f in o["findings"]:
            print(" ", f)
        print("wrote", path)
        return
    if a.cmd == "nowcast":
        from . import nowcast as nc
        from .jsonout import write
        o = nc.build(nc.download(), n_perm=300 if a.quick else nc.N_PERM, n_fake=30 if a.quick else nc.N_FAKE)
        path = write(o, a.out, "nowcast.json")
        for f in o["findings"]:
            print(" ", f)
        print("wrote", path)
        return
    if a.cmd == "edges":
        from . import atlas, discovery, labs, unusual
        from .jsonout import write
        adl = atlas.download(fred=False)
        P, meta = atlas.panel(adl)
        dl = labs.download()
        udl = unusual.download()
        um = unusual.meta()
        o = discovery.build(P, meta, S=labs.shiller(dl), unusual=unusual.monthly(udl), unusual_meta=um, computed_meta=um, computed_signals=unusual.computed,
                            daily={"brent": labs.daily(dl, "brent"), "wti": labs.daily(dl, "wti"), "natgas": labs.daily(dl, "gas")}, quick=a.quick)
        path = write(o, a.out, "edges.json")
        for f in discovery.summary(o):
            print(" ", f)
        print("wrote", path)
        return
    if a.cmd == "verify":
        from . import atlas, crossfield, decide, labs
        from .jsonout import write
        adl = atlas.download(fred=False)
        o = crossfield.evaluate_engine(decide.data(labs.shiller(labs.download()), adl["raw"]))
        path = write(o, a.out, "verify.json")
        for f in crossfield.summary(o):
            print(" ", f)
        print("wrote", path)
        return
    if a.cmd == "geometry":
        from . import atlas, geometry, labs
        from .jsonout import write
        adl = atlas.download(fred=False)
        o = geometry.build(labs.download(), adl["raw"], atlas_dl=adl)
        path = write(o, a.out, "geometry.json")
        for t in o["tests"]:
            print(f"  q {t['q']:.3f}  p {t['p']:.3f}  {t['test']}")
        for f in o["findings"]:
            print(" ", f)
        print("wrote", path)
        return
    if a.cmd == "portfolio":
        from . import atlas, labs, portfolio
        from .jsonout import write
        o = portfolio.build(labs.download(), atlas.download(fred=False)["raw"], quick=a.quick)
        path = write(o, a.out, "portfolio.json")
        n = o["now"]
        print(f"decision {portfolio._mix(n['decision'])} (regime optimum {portfolio._mix(n['optimum'])}; gate {n['gate']:.0%} toward {n['gate_policy']})")
        for k, p in o["perf"].items():
            print(f"  {k:14s} Sharpe {p['sharpe']:.2f}  real growth {p['cagr']:+.1%}  worst {p['maxdd']:.0%}  utility t {p['utility_t']:+.1f}")
        for f in o["findings"]:
            print(" ", f)
        print("wrote", path)
        return
    if a.cmd == "decide":
        from . import decide, labs, mind
        from .jsonout import write
        K = {k["id"]: k for k in mind.load_knowledge()}
        cape = (K.get("val-cape-2026-10-20") or {}).get("value")
        try:
            from . import atlas
            gh = atlas.download(fred=False)["raw"]          # carries the 10-year yield past where Shiller's series stops
        except Exception:  # noqa: BLE001
            gh = None
        from .jsonout import clean
        # v0.47: the 10-year yield is the run's own (macro.json, written earlier in the same run), not a constant typed
        # here; when that file is missing the old constant is used and labelled as assumed. The CAPE is still the
        # knowledge base's reading, and now says which one and from what day.
        y10, y10_note = decide_y10(a.out)
        o = clean(decide.build(labs.download(), cape_now=cape, y10_now=y10, quick=a.quick, gh=gh))
        notes = ((o.get("now") or {}).get("inputs") or {}).get("notes")
        if isinstance(notes, dict):
            if isinstance(notes.get("y10"), dict):
                notes["y10"].update(y10_note)
            if isinstance(notes.get("cape"), dict):
                kc = K.get("val-cape-2026-10-20") or {}
                notes["cape"].update({"as_of": kc.get("as_of"), "knowledge_id": kc.get("id"), "source_url": kc.get("source_url"),
                                      "assumed": True, "note": "a dated reading from the knowledge base, not refreshed by the daily run"})
            if gh is None:
                notes["mirror"] = {"available": False, "note": "the GitHub mirrors did not answer; the 10-year yield history stops where Shiller's file does"}
        o["content_sha256"] = decide.content_hash(o)        # v0.42.5: the page prefers the published package when its content differs
        o["computed_utc"] = __import__("datetime").datetime.now(__import__("datetime").timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        path = write(o, a.out, "decision.json")
        if a.json:
            print(json.dumps(o["now"], default=float, indent=1))
            return
        n = o["now"]
        print(f"decision {n['exposure']:.2f}x stocks (engine {n['engine_exposure']:.2f}x, evidence gate {n['gate']['value']:.0%}); hedge: {n['hedge']['name']}")
        print(f"  regime: {n['regime']['K']} states, stressed next month {n['regime']['next'][n['regime']['worst']]:.0%}; changepoint in the last 6 months {n['changepoint']['recent']:.0%}")
        print("  models:", ", ".join(f"{o['now']['models']['names'][k]} {v:.0%}" for k, v in n["models"]["weights"].items()))
        print("  forecasts (12m real):", ", ".join(f"{n['forecasts']['names'][k]} {v:+.1%}" for k, v in n["forecasts"]["now"].items()), f"-> stacked {n['forecasts']['stacked']:+.1%}")
        for d in n["drivers"]:
            print(f"  without {d['part']}: {d['without']:.2f}x")
        for f in o["findings"]:
            print(" ", f)
        print("wrote", path)
        return
    if a.cmd == "rl":
        from . import labs, rl
        from .jsonout import write
        o = rl.build(labs.download())
        print("wrote", write(o, a.out, "rl.json"))
        for f in o["findings"]:
            print(" ", f)
        return
    if a.cmd == "deeprl":
        from . import deeprl
        from .jsonout import write
        o = deeprl.build(quick=a.quick)
        print("wrote", write(o, a.out, "deeprl.json"))
        for f in o["findings"]:
            print(" ", f)
        return
    if a.cmd == "trader":
        return _trade(a)
    if a.cmd == "broker":
        from . import broker as br
        from pathlib import Path as _P
        if a.action == "init":
            p = br.PRIVATE / "broker.toml"
            if not p.exists():
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(br.broker_template())
            print("wrote", p)
            return
        if a.action == "orders":
            print(json.dumps(br.OrderJournal("robinhood_mcp", "agentic").all(), indent=1))
            return
        if a.action == "resolve":
            if not a.client_id:
                raise SystemExit("broker resolve needs the client id of the unknown order")
            print(json.dumps(br.resolve(a.client_id, order_id=a.order_id, not_sent=a.not_sent), indent=1))
            return
        b = br.MCPBroker()
        if a.action == "probe":
            print(json.dumps(b.probe(), indent=1, default=str))
            return
        disc = b.oauth.discover()
        asm = disc.get("authorization_server")
        if not asm:
            raise SystemExit("no authorization server found behind the MCP endpoint; see docs/TRADING.md")
        b.oauth.register(asm)
        print(json.dumps(b.oauth.login(asm), indent=1))
        return
    if a.cmd == "positions":
        from . import datahub
        p = datahub.import_positions(a.csv)
        if a.write:
            from pathlib import Path
            Path(a.write).write_text(json.dumps(p, indent=1))
            print(f"wrote {len(p['weights'])} positions to {a.write} (keep it out of git)")
        else:
            print(json.dumps({"positions": [{"symbol": k, "weight": round(v, 6)} for k, v in p["weights"].items()]}, indent=1))
        return
    if a.cmd == "triage":
        from .assumptions import triage
        t = triage(a.sharpe, a.years, a.trials, a.periods, a.skew, a.kurt, a.published, a.cost_bps, a.turns, a.vol)
        print(f"claimed Sharpe {t['sharpe']:.2f}; after costs {t['net']:.2f}; after {t['decay']:.0%} expected decay {t['live']:.2f}")
        print(f"chance the true Sharpe beats zero {t['psr']:.0%}; beats the best of {a.trials} lucky tries ({t['emax_annual']:.2f}) {t['dsr']:.0%}")
        print(f"minimum backtest for {a.trials} tries: {t['minbtl_years']:.1f} years ({'enough' if t['enough_data'] else 'not enough'} at {a.years:g}); verdict: {t['verdict']}")
        return
    if a.cmd == "erp":
        from .damodaran import implied_erp
        e = implied_erp(a.level, a.cash_yield, a.growth, a.rf)
        print("no solution for these inputs" if e["r"] is None else f"expected return {e['r']:.2%}; implied equity risk premium {e['erp']:.2%} over {a.rf:.2%}")
        return
    if a.cmd == "dcf":
        from .damodaran import narrative_dcf
        d = narrative_dcf(a.revenue, a.growth, a.margin, a.target, a.years_to_target, a.sales_to_capital, wacc_start=a.wacc, wacc_mature=a.wacc_mature, rf=a.rf,
                          p_fail=a.p_fail, debt=a.debt, cash=a.cash, shares=a.shares)
        for r in d["rows"]:
            print(f"  year {r['year']:2d}  growth {r['growth']:6.1%}  revenue {r['revenue']:10.1f}  margin {r['margin']:5.1%}  FCFF {r['fcff']:9.1f}  WACC {r['wacc']:5.2%}")
        print(f"value of operations {d['ev']:.1f} ({d['terminal_share']:.0%} from the terminal value, terminal growth {d['g_terminal']:.2%}); equity per share {d['per_share']:.2f}")
        return
    if a.cmd == "atlas":
        from . import atlas
        from .jsonout import write
        r = atlas.build(atlas.download(fred=not a.no_fred))
        r["findings"] = atlas.summary(r)
        print("wrote", write(r, a.out, "atlas.json"))
        for f in r["findings"]:
            print(" ", f)
        return
    if a.cmd == "mcp":
        from .mcp_server import Context, serve
        serve(Context(a.data, a.config))
        return
    if a.cmd == "demo":
        cfg = default_config()
        cfg.data.source = "synthetic"
        rep = analyze(cfg, load_inputs(cfg), *research_line(a.out))
        print(json.dumps(rep["summary"], indent=1, default=str))
        print("wrote", write_report(rep, a.out))
    elif a.cmd == "macro":
        import pandas as pd
        from .jsonout import write
        from .macro import FRED_IDS, analyze_macro
        failed = {}
        if a.csv:
            fred = pd.read_csv(a.csv, index_col=0, parse_dates=True)
        else:
            from .data.fred_source import FredSource
            src = FredSource()
            fred = src.series(FRED_IDS)
            failed = src.failed
        rep = analyze_macro(fred, failed=failed)
        if not a.csv and src.fallbacks:       # v0.42.1: series FRED refused, taken from their stand-ins
            rep["fallbacks"] = dict(src.fallbacks)
            print(f"{len(src.fallbacks)} series from stand-ins: {src.fallbacks}")
        if failed:
            print("FRED series that failed:", failed, file=sys.stderr)
        print(json.dumps(rep["latest"], indent=1))
        print("wrote", write(rep, a.out, "macro.json"))
    elif a.cmd == "run":
        cfg = load_config(a.config)
        rep = analyze(cfg, load_inputs(cfg), *research_line(a.out))
        print(json.dumps(rep["summary"], indent=1, default=str))
        print("wrote", write_report(rep, a.out))
    elif a.cmd == "cost":
        from .data.databento_source import DatabentoSource
        cfg = load_config(a.config)
        src = DatabentoSource(equities_dataset=cfg.data.equities_dataset)
        usd = src.estimate_cost(cfg.universe.equities, cfg.data.start, cfg.data.end)
        print(f"{src.equities_dataset_for(cfg.data.start)} ohlcv-1d, {len(cfg.universe.equities)} symbols "
              f"from {cfg.data.start}: ${usd:,.2f}")
    elif a.cmd == "capex":
        from .data.edgar_source import EdgarSource
        src = EdgarSource(a.ua)
        from .fundamentals import analyze_company, from_companyfacts
        out, failed, ttm = {}, [], {}
        for t in a.tickers:
            try:
                facts = src.facts(t)
                df = src.fundamentals(t, facts).tail(12)
            except Exception as exc:          # a new listing may not have XBRL facts yet
                failed.append(f"{t}: {exc}")
                continue
            try:
                ttm[t] = analyze_company(from_companyfacts(facts))
            except Exception as exc:
                failed.append(f"{t} (trailing twelve months): {exc}")
            usd = ["ocf", "capex", "fcf", "long_term_debt", "cash"]
            df[usd] = df[usd] / 1e9
            print(f"\n{t} ($bn)\n", df.round(2).to_string())
            out[t] = df.reset_index(names="quarter_end")
        if failed:
            print("\nskipped:", *failed, sep="\n  ", file=sys.stderr)
        if a.json:
            from pathlib import Path
            from .jsonout import write
            carried = {}
            if Path(a.json).exists():               # v0.44.1: a company the SEC refused today keeps its last good table, marked as carried
                try:
                    prev = json.loads(Path(a.json).read_text())
                except (OSError, ValueError):
                    prev = {}
                for t in a.tickers:
                    if t not in out and t in (prev.get("companies") or {}):
                        out[t] = prev["companies"][t]
                        if t in (prev.get("ttm") or {}) and t not in ttm:
                            ttm[t] = prev["ttm"][t]
                        carried[t] = (prev.get("carried") or {}).get(t) or str(prev.get("generated_utc") or "")[:10] or prev.get("as_of") or "an earlier run"
            # v0.47: as_of is the date of the data (the newest quarter end among the companies), not the day the
            # command ran; the run time is generated_utc. Before, a file of September filings carried today's date.
            import datetime as _dt
            ends = [str(m.get("quarter_end"))[:10] for m in ttm.values() if isinstance(m, dict) and m.get("quarter_end")]
            print("wrote", write({"units": "USD billions", "as_of": max(ends) if ends else None,
                                  "generated_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "companies": out, "ttm": ttm,
                                  "skipped": failed, "carried": carried}, Path(a.json).parent, Path(a.json).name))
    elif a.cmd == "status":
        from .status import build_status
        from .jsonout import write
        stat = build_status(a.out)
        print(json.dumps({k: stat[k] for k in ("ok", "failed", "warnings", "generated_utc")}, indent=1))
        for c in stat["checks"]:      # v0.47: a warning is reported and leaves the run green; a failure turns it red (daily.yml, Status check)
            print(("PASS " if c["ok"] else "WARN " if c.get("level") == "warn" else "FAIL ") + c["name"] + (f": {c['detail']}" if c["detail"] else ""))
        print("wrote", write(stat, a.out, "status.json"))
    elif a.cmd == "reason":
        from .jsonout import write
        from .reasoner import build
        res = build(a.out)
        best = res["alternatives"]["optimal"]
        print("posterior", [round(x, 3) for x in res["posterior"]["posterior"]])
        print("optimal (equity, hedge ratio, put premium, gold):", best["port"] if best else None)
        print("wrote", write(res, a.out, "reason.json"))
    elif a.cmd == "research":
        from .jsonout import write
        from .research import SOURCES, compact, download, run
        if a.data:                            # offline: shiller.csv, cpi.csv, y10.csv, brent.csv, vix.csv, gold.csv
            import pandas as pd
            from pathlib import Path
            raw = {k: pd.read_csv(Path(a.data) / f"{k}.csv") for k in SOURCES}
        else:
            raw = download()
        res = run(raw)
        hl = res["hedge_line"]
        if hl["status"] == "ok":
            print(f"hedge line {hl['line']:.2%} (band {hl['zone'][0]:.2%} to {hl['zone'][1]:.2%}, chosen on data through {hl['trained_through']}); ", end="")
        else:
            print(f"hedge line: {hl['status'].replace('_', ' ')}; ", end="")
        print(f"latest 36-month inflation {hl['latest']['infl_avg']:.2%}, correlation {hl['latest']['corr']:+.2f}")
        print("wrote", write(compact(res), a.out, "research.json"))      # the page reads this shape directly
    elif a.cmd in ("brain", "buyside"):
        from .jsonout import write
        from .research import SOURCES, download
        if a.data:
            import pandas as pd
            from pathlib import Path
            raw = {k: pd.read_csv(Path(a.data) / f"{k}.csv") for k in SOURCES}
        else:
            raw = download()
        if a.cmd == "brain":
            from .brain import run as run_brain
            res = run_brain(raw)
            flip = res["y10_eq_corr"]
            print(f"10-year yield vs stocks, monthly correlation: {flip['low_inflation']:+.2f} (1990-2021), {flip['inflation']:+.2f} (2022 on)")
            print("wrote", write(res, a.out, "brain.json"))
        else:
            from .buyside import run as run_buy
            res = run_buy(raw)
            print(f"tail: 97.5% monthly shortfall normal {res['tail']['normal']:.1%}, Student-t {res['tail']['student_t']:.1%}, "
                  f"history {res['tail']['historical']:.1%}")
            print("wrote", write(res, a.out, "buyside.json"))
    elif a.cmd == "feeds":
        from pathlib import Path
        from .feeds import load_config as load_feeds, run as run_feeds, token_from_env
        from .jsonout import write
        hist_path = Path(a.out) / "feeds_history.json"
        history = json.loads(hist_path.read_text()) if hist_path.exists() else {}
        doc, history = run_feeds(load_feeds(a.config), history, token=token_from_env())
        print(doc["bluf"])
        print(f"read {doc['sources']['read']} items; {len(doc['sources']['failed'])} sources failed or skipped")
        print("wrote", write(doc, a.out, "feeds.json"))
        print("wrote", write(history, a.out, "feeds_history.json"))
    elif a.cmd == "sources":
        from .jsonout import write
        from .sources import run as run_sources
        res = run_sources(a.feeds)
        print(f"{res['count']} sources: {res['by_kind']}")
        print("wrote", write(res, a.out, "sources.json"))
    elif a.cmd == "journal":
        from .decisions import scorecard
        doc = json.loads(open(a.path).read())
        recs = doc.get("decisions", doc) if isinstance(doc, dict) else doc
        print(json.dumps(scorecard([r for r in recs if not r.get("example")]), indent=1, default=str))
    elif a.cmd == "kalshi":
        from .data.kalshi_source import KalshiSource, implied_probabilities
        print(implied_probabilities(KalshiSource().markets(a.series)).head(30).to_string())
