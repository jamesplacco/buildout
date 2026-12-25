  /* =====================================================================================
     v0.38: THE TRACK RECORD, THE HEDGE TEST, AND THE FRONT DOOR. Reads SNAP38 (scripts/snapshot_v38.py from
     buildout/track.py and the ledger). Three records, never on one chart: the backtest (in-sample), the walk-forward
     (out-of-sample, costs charged, universe chosen point in time) and the live paper record (the hash-chained
     ledger). Then sizing as the product, the named weeks replayed, the bond hedge tested by regime against its
     alternatives, and the home page a reader can take in within a minute.
     ===================================================================================== */
  const T38 = () => (typeof SNAP38 !== "undefined" && SNAP38 && SNAP38.pit ? SNAP38 : null);
  // v0.47: a part of the record that only a release computes is labeled with the snapshot's date when the rest of
  // the record on screen is the daily one (SNAP38.kept, set in boot.js). k is a block ("universe") or a policy ("call_rl").
  const keptOn = (k) => { const T = T38(); return !!(T && T.kept && (T.kept.blocks.includes(k) || T.kept.policies.includes(k))); };
  const keptTag = (k) => (keptOn(k) ? ` (as of ${isoNice(T38().kept.asof)})` : "");
  const keptNote = (k, what, plural) => (keptOn(k) ? ` ${what} ${plural ? "are" : "is"} from the release snapshot, on data through ${isoNice(T38().kept.asof)}; the record beside ${plural ? "them" : "it"} runs through ${isoNice(T38().asof)}.` : "");
  const tP = (v, d = 1) => (fin(v) ? pctPlain(v, d) : "n/a");
  const tS = (v, d = 1) => (fin(v) ? pct(v, d) : "n/a");
  const T_ORDER_ALL = ["call", "call_short", "call_simple", "call_rl", "product", "vm_rule", "bond30", "hold"];
  const T_ORDER = T_ORDER_ALL;     // policies a build does not carry are skipped where the table is filled
  const CONTACT = { name: "James Placco", links: [["LinkedIn", "https://www.linkedin.com/in/james-placco/"]] };     // set in one place

  // v0.49: the brief's names for the policies it shows
  const BRIEF_POLICY = { call: "The rule", call_short: "The rule with the index short", hold: "Held in full", qqq: "Nasdaq-100" };
  const polName = (k) => (BUILD_CORE && BRIEF_POLICY[k]) || (k === "qqq" ? "Nasdaq-100 (QQQ)" : SNAP38.policy_name[k]);
  function trackCurve(box, W, keys, title, height = 260) {
    const col = { call: "var(--accent)", call_short: "var(--s2)", product: "var(--s3)", vm_rule: "var(--s4)", bond30: "var(--s5)", call_rl: "#8e5bd1", call_simple: "#b07bd9", hold: "var(--muted)", qqq: "var(--warn)" };
    const series = keys.filter((k) => W.curve[k]).map((k) => ({ name: polName(k), color: col[k], width: k === "call" ? 2.5 : 1.5, pts: W.curve[k].map(([d, v]) => [Date.parse(d), v]) }));
    const p0 = series[0].pts;
    xyChart(box, { series, yfmt: (v) => "$" + fx(v, 2), xfmt: dateLabel, xticks: yearTicks(p0[0][0], p0[p0.length - 1][0]), label: title, height, snapXs: p0.map((p) => p[0]) });
  }

  function policyTable(table, W, which) {
    fillTable(table, ["Policy", "CAGR, net of costs", "CAGR before costs", "Volatility", "Sharpe", "Max drawdown", "Months up", "Turnover a year", "Market beta", "Rates beta", "2022"],
      T_ORDER.filter((k) => W.policies[k]).map((k) => { const p = W.policies[k], n = p[which], g = p.gross, ex = n.exposure || {};
        return [SNAP38.policy_name[k] + keptTag(k), tS(n.cagr), tS(g.cagr), tP(n.vol), fx(n.sharpe, 2), tP(n.maxdd, 0), tP(n.hit_month, 0), fin(n.turnover_yr) ? fx(n.turnover_yr, 1) + "x" : "n/a", fx(ex.market, 2), fx(ex.rates, 2), tS(n.y2022, 0)]; })
        .concat([["Nasdaq-100 (QQQ), for reference", tS(W.bench.cagr), tS(W.bench.cagr), tP(W.bench.vol), fx(W.bench.sharpe, 2), tP(W.bench.maxdd, 0), tP(W.bench.hit_month, 0), "", "1.00", "", tS(W.bench.y2022, 0)]]), 1);
  }

  async function saveTearsheet(btn, note) {
    const T = T38();
    if (!T) return;
    // v0.47: with the daily record on screen the tear sheet is the file the daily run rebuilds, not the copy built into the page
    if (T.kept || !T.tearsheet_pdf_b64) {
      const a = h("a", null, `Open the tear sheet (PDF), through ${isoNice(T.asof)}`); a.href = "tearsheet.pdf"; a.target = "_blank"; a.rel = "noopener";
      note.replaceChildren(a);
      return;
    }
    try {
      const dl = window.claude && typeof window.claude.use === "function" ? await window.claude.use("downloads") : null;
      const bytes = Uint8Array.from(atob(T.tearsheet_pdf_b64), (c) => c.charCodeAt(0));
      if (dl) { await dl.save({ filename: `buildout-tearsheet-${T.asof}.pdf`, data: new Blob([bytes]) }); note.textContent = "Saved."; return; }
      const a = h("a", null, "Open the tear sheet (PDF)"); a.href = "tearsheet.pdf"; a.target = "_blank"; a.rel = "noopener";
      note.replaceChildren(a);
    } catch (e) {
      note.textContent = e && e.code === "declined" ? "Not saved." : "The download could not start here; the PDF is in the repository as site/tearsheet.pdf.";
    }
  }

  function renderLive(T) {
    const L = T.live || {}, box = $("#tr-live-curve"), S = L.series || [];
    if (!L.marked_days || !S.length) {
      $("#tr-live-p").textContent = `${L.calls || 0} call(s) logged; no trading day has been marked yet. The record starts on the first call's effective date and grows every weekday.`;
      fillTable($("#tr-live"), ["Date", "Size held", "Unhedged", "Hedged"], []);
      if (box) box.replaceChildren();
      return;
    }
    // v0.47: the rule the marks follow, and the calls whose governing date was restated under it
    const RS = (T.ledger && Array.isArray(T.ledger.entries) ? T.ledger.entries : []).filter((e) => restatedRow(e));
    const sat = RS.length && RS.every((e) => isoOk(e.ts_utc) && new Date(e.ts_utc).getUTCDay() === 6);
    const num = (n) => ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"][n] || String(n);
    const rule = `A call is marked from the first close after it was written${RS.length ? `; ${num(RS.length)} call${RS.length === 1 ? "" : "s"} written ${sat ? "on a Saturday" : "after the session's close"} ${RS.length === 1 ? "was" : "were"} moved one session later in v0.47 (${tS(L.total, 2)} either way)` : ""}. `;
    $("#tr-live-p").textContent = `${rule}${L.marked_days} trading day${L.marked_days === 1 ? "" : "s"} marked, from ${isoNice(L.first_effective)} to ${isoNice(L.last_mark)}: ${tS(L.total, 1)} for the call as sized (the rest in cash) and ${tS(L.total_hedged, 1)} for full size with the call's Nasdaq-100 short, against ${tS(L.book_total, 1)} for the book held at 1.00x and ${tS(L.qqq_total, 1)} for the Nasdaq-100. Each day uses the call in force that day, after costs. ${coverageTxt(L, true)}${flaggedTxt(L)}${L.marked_days < 20 ? "Too few days to annualize or to read anything into; it is here so the record cannot be chosen after the fact." : ""}`;
    if (box) {
      box.replaceChildren();
      const xs = S.map((r) => Date.parse(r[0]));
      xyChart(box, { series: [
        { name: "The call, as sized", color: "var(--accent)", width: 2.2, pts: S.map((r) => [Date.parse(r[0]), r[1]]) },
        { name: "The names with the short", color: "var(--s2)", width: 1.6, pts: S.map((r) => [Date.parse(r[0]), r[2]]) },
        { name: "The book at 1.00x", color: "var(--muted)", width: 1.2, pts: S.map((r) => [Date.parse(r[0]), r[3]]) }],
        yfmt: (v) => "$" + fx(v, 3), xfmt: dateLabel, xticks: (xs.length > 1 ? [0, xs.length - 1] : [0]).map((i) => [xs[i], isoNice(S[i][0]).replace(/, \d{4}$/, "")]), label: `Live paper, growth of $1 since ${isoNice(L.first_effective)}: the call ${tS(L.total, 1)}, the names with the short ${tS(L.total_hedged, 1)}, the book ${tS(L.book_total, 1)}`, height: 200, snapXs: xs });
    }
    fillTable($("#tr-live"), ["Date", "Size held", "The call", "The names with the short", "The book at 1.00x"],
      S.slice(-10).reverse().map((r) => [isoNice(r[0]), xx(r[4]), tS(r[1] - 1, 2), tS(r[2] - 1, 2), tS(r[3] - 1, 2)]), 1);
  }

  // v0.42.6: the universe checks' verdict on the two claims the record makes. The baskets (funds whose members
  // someone else chose before 2018) carry no selection by this engine, so they say whether a claim is about the
  // rule or about the nine names.
  function universeVerdict(T) {
    const U = T && T.universe;
    if (!U || !Array.isArray(U.rows)) return null;
    const by = Object.fromEntries(U.rows.map((r) => [r.key, r])), B = U.rows.filter((r) => r.basket), pit = by.pit;
    if (!pit || !B.length || !pit.vs_index) return null;
    const cutsDD = U.rows.every((r) => r.policies.call.maxdd < r.policies.hold.maxdd - 1e-9);
    const callBeatsHold = U.rows.filter((r) => r.policies.call.sharpe > r.policies.hold.sharpe).length;
    const a0 = pit.vs_index.alpha_ann;
    // the hedged row's edge is the names when the names beat the index by more than any basket did, and the short beat the cut on them
    const edgeIsNames = a0 > 0 && B.every((r) => r.vs_index.alpha_ann < a0) && pit.policies.call_short.sharpe > pit.policies.call.sharpe;
    const short = (r) => { const t = r.label.replace(/ \(.*$/, ""); return /^The /.test(t) ? "the " + t.slice(4) : t.charAt(0).toLowerCase() + t.slice(1); };
    const alpha = (r) => `${r.vs_index.alpha_ann >= 0 ? "+" : MINUS}${fx(Math.abs(r.vs_index.alpha_ann) * 100, 1)}% a year${fin(r.vs_index.alpha_t) ? ` (t ${r.vs_index.alpha_t >= 0 ? "" : MINUS}${fx(Math.abs(r.vs_index.alpha_t), 1)})` : ""}`;
    return { U, by, B, pit, cutsDD, callBeatsHold, edgeIsNames, short, alpha, others: B.filter((r) => fin(r.vs_index.alpha_t)) };
  }

  function renderUniverse(T) {
    const sec = $("#tr-univ-s"), V = universeVerdict(T);
    if (!sec) return;
    sec.hidden = !V;
    if (!V) return;
    const U = V.U, P = (r, k) => r.policies[k], sg = (v, d = 2) => (v >= 0 ? "+" : MINUS) + fx(Math.abs(v), d);
    $("#tr-univ-p").textContent = `The walk-forward record ranks ${U.candidates.length} candidates each January on data to that date, but the ${U.candidates.length} were chosen in 2026, so the record cannot say how much of its level is the list. These rows run the same sizing rule, the same costs and the same dates on other universes. Two are stricter lists: the candidates that already had a year of prices at the end of 2017 (${U.frozen.length} names; ${U.listed_later.join(" and ")} listed later and can never enter), and that list without ${U.top_name}, the name whose removal costs holding the most. Three are funds that existed before 2018 and whose members someone else chose; their returns carry their own losers, so this engine selected nothing in them and the rule is the only thing under test. What none of this can do: add a company that failed and left the data. No source this build can reach carries delisted names, so a broad historical universe is still untested.${keptNote("universe", "These checks", true)}`;
    fillTable($("#tr-univ"), ["Universe", "Holding: a year", "Sharpe", "Worst fall", "The call: Sharpe", "Worst fall", "Average size", "The names with the short: Sharpe", "Worst fall", "Average short", "Beta to the Nasdaq-100", "Return the index does not explain, a year", "t"],
      U.rows.map((r) => [r.label, tS(P(r, "hold").cagr), fx(P(r, "hold").sharpe, 2), tP(P(r, "hold").maxdd, 0), fx(P(r, "call").sharpe, 2), tP(P(r, "call").maxdd, 0), xx(P(r, "call").avg_gross),
        fx(P(r, "call_short").sharpe, 2), tP(P(r, "call_short").maxdd, 0), tP(P(r, "call_short").avg_short, 0), fx(r.vs_index.beta, 2), tS(r.vs_index.alpha_ann), fin(r.vs_index.alpha_t) ? sg(r.vs_index.alpha_t, 1) : "n/a"]), 1);
    const pit = V.pit, lvl = V.B.map((r) => `${V.short(r)} ${tS(P(r, "hold").cagr, 0)}`).join(", ");
    const gaps = V.B.map((r) => P(pit, "hold").cagr - P(r, "hold").cagr), gmin = Math.min(...gaps), gmax = Math.max(...gaps);
    const fz = V.by.frozen, ex = V.by.ex_top, parts = [];
    parts.push(`The level is mostly the list. Holding the point-in-time nine grew ${tS(P(pit, "hold").cagr, 0)} a year; the baskets grew less (${lvl}). A candidate list written in 2026 was worth ${fx(gmin * 100, 0)} to ${fx(gmax * 100, 0)} points a year over a basket someone else chose before 2018, and that part of the record is selection, not evidence of anything the engine does.`);
    if (fz) parts.push(`Inside the list, the choice of names matters little: frozen at the end of 2017, holding earned a Sharpe of ${fx(P(fz, "hold").sharpe, 2)} against ${fx(P(pit, "hold").sharpe, 2)}${ex ? `, and ${fx(P(ex, "hold").sharpe, 2)} without ${U.top_name}` : ""}, because the rule picks by trading volume and the next name steps in.`);
    parts.push(V.cutsDD ? `The rule's claim holds on every universe: the call cut the worst fall in all ${U.rows.length} (${V.B.map((r) => `${V.short(r)} from ${tP(P(r, "hold").maxdd, 0)} to ${tP(P(r, "call").maxdd, 0)}`).join(", ")}), and it ${V.callBeatsHold === 0 ? "gave up Sharpe ratio in every one" : `raised the Sharpe ratio in ${V.callBeatsHold} of ${U.rows.length}`}. Sizing to the limits is risk control with a cost, off the list as on it.${(() => { const over = U.rows.filter((r) => P(r, "call").maxdd > 0.25); return over.length ? ` The cap is not a stop: on ${over.length} of ${U.rows.length} the call's worst realized fall was deeper than the 25% it is sized to (${over.map((r) => `${V.short(r)} ${tP(P(r, "call").maxdd, 1)}`).join(", ")}), because the 25% is a modeled 95th percentile from a constant-volatility simulation.` : ""; })()}`
      : `The call did not cut the worst fall on every universe: the rule's protection is not general.`);
    const thin = V.B.filter((r) => P(r, "call_short").maxdd > 0.30);
    parts.push((V.edgeIsNames ? `The hedged row's edge is the names, not the hedge. A short of the index leaves the return the index does not explain. By regression on the Nasdaq-100 that was ${V.alpha(pit)} for the nine names${V.others.length ? `, ${V.others.map((r) => `${V.alpha(r)} for ${V.short(r)}`).join(" and ")}` : ""}. The names with the short earned ${fx(P(pit, "call_short").sharpe, 2)} on the nine because they beat the index by that much, and that they would is what a list written in 2026 knew.`
      : `By regression on the Nasdaq-100, the return the index does not explain was ${V.alpha(pit)} for the nine names${V.others.length ? `, ${V.others.map((r) => `${V.alpha(r)} for ${V.short(r)}`).join(" and ")}` : ""}.`)
      + (thin.length ? ` Nor is the hedged row always on offer: for ${thin.map((r) => V.short(r)).join(" and ")} the rule found no index short inside the limits in most months (average short ${thin.map((r) => tP(P(r, "call_short").avg_short, 0)).join(" and ")} of NAV), so full size with the short fell ${thin.map((r) => tP(P(r, "call_short").maxdd, 0)).join(" and ")}, close to holding. A basket the index explains less well can be brought inside the limits only by cutting; on the index itself a short is a cut.` : ""));
    $("#tr-univ-read").textContent = parts.join(" ");
    const L = U.leave_one_out || [];
    fillTable($("#tr-loo"), ["Left out", "Holding: a year", "Sharpe", "Worst fall", "Change in a year's growth"], L.map((r) => [r.without, tS(r.cagr), fx(r.sharpe, 2), tP(r.maxdd, 0), sg(r.d_cagr * 100, 1) + " pts"]), 1);
    const worst = L[0], best = L[L.length - 1];
    $("#tr-loo-n").textContent = worst && best ? `Holding the frozen list grew ${tS(U.hold_frozen.cagr)} a year (Sharpe ${fx(U.hold_frozen.sharpe, 2)}). Leaving one name out changes that by ${sg(worst.d_cagr * 100, 1)} (${worst.without}) to ${sg(best.d_cagr * 100, 1)} points (${best.without}): each January the nine most traded names are held, so a name left out is replaced by the tenth, and several replacements did better than the name they replaced. No single pick carries the record. Holding only, costs charged, no sizing rule.` : "";
  }

  function renderTrack() {
    const T = T38(), tiles = $("#tr-tiles");
    if (!tiles) return;
    if (!T) { tiles.replaceChildren(h("p", "empty", "The track record is not in this build.")); return; }
    const W = T.pit, C = W.policies.call, CS = W.policies.call_short, Hd = W.policies.hold, L = T.live, V = T.ledger && T.ledger.verify;
    const bt = T.backtest, Q = W.bench;
    const cov = coverageTxt(L);
    const liveTxt = L.marked_days ? `${tS(L.total, 1)} over ${L.marked_days} trading day${L.marked_days === 1 ? "" : "s"}` : "no days marked yet";
    const liveFrom = (L.first_effective || L.first_call) ? isoNice((L.first_effective || L.first_call).slice(0, 10)) : "Nov 4, 2026";
    if (BUILD_CORE) {            // v0.49: the brief: four numbers against their two benchmarks, and the three records in plain words
      rsKpi(tiles, [
        [tP(C.net.maxdd, 0), "Worst loss under the rule", `held in full ${tP(Hd.net.maxdd, 0)}; Nasdaq-100 ${tP(Q.maxdd, 0)}`],
        [tS(C.net.cagr, 1), "Return a year under the rule", `held in full ${tS(Hd.net.cagr, 1)}; Nasdaq-100 ${tS(Q.cagr, 1)}`],
        [fx(C.net.sharpe, 2), "Sharpe ratio under the rule", `held in full ${fx(Hd.net.sharpe, 2)}; Nasdaq-100 ${fx(Q.sharpe, 2)}`],
        [String(L.calls || 0), "Live calls on record", `${liveTxt} since ${liveFrom}${cov ? `; ${cov}` : ""}`]]);
      fillTable($("#tr-three"), ["Record", "What it is", "Result", "Can it be flattered?"], [
        ["1. Backtest", "Today's size applied to the whole history, on today's nine stocks", `${tS(bt.stats.cagr, 1)} a year, worst loss ${tP(bt.stats.maxdd, 0)}`, "Yes. The stocks and the size were both chosen knowing the history"],
        ["2. Simulation", "The size recomputed every month from what was known then, trading costs charged. Also called a walk-forward test", `${tS(C.net.cagr, 1)} a year, worst loss ${tP(C.net.maxdd, 0)}, Sharpe ratio ${fx(C.net.sharpe, 2)}`, "Partly. The rules were designed in 2026, with the history in view"],
        ["3. Live", "Calls logged before they take effect, then marked every trading day", `${liveTxt} (too short to judge)`, "No. Each call is timestamped before its first day"]], 4);
      $("#tr-three-p").textContent = `Judge a rule by calls made in advance. The backtest knows the future. The simulation uses only what was known at each date. The live record cannot be changed after the fact, and it started ${liveFrom}.`;
    } else {
      rsKpi(tiles, [
        [String(L.calls || 0), "Calls in the ledger", V && V.ok ? `hash chain verified; the first governs from ${isoNice(governsFrom(T.ledger.entries[0]))}` : "ledger does not verify"],
        [fx(C.net.sharpe, 2), "Walk-forward Sharpe, the call", `${isoNice(C.net.from)} to ${isoNice(C.net.to)}, net of costs; holding: ${fx(Hd.net.sharpe, 2)}`],
        [tP(C.net.maxdd, 0), "Worst drawdown, the call", `holding the book: ${tP(Hd.net.maxdd, 0)}; the Nasdaq-100: ${tP(W.bench.maxdd, 0)}`],
        [fx(CS.net.sharpe, 2), "Sharpe, the names with the call's short", `worst drawdown ${tP(CS.net.maxdd, 0)}; 2022 ${tS(CS.net.y2022, 0)} (holding ${tS(Hd.net.y2022, 0)})`]]);
      // the three records
      fillTable($("#tr-three"), ["Record", "What it is", "Span", "Reading", "Can it have been fitted?"], [
        ["1. Backtest", `The full-history size (${xx(bt.size)}, ${bt.binding.replace(/_/g, " ")} binding) applied to the same history, on today's nine names`, `${isoNice(bt.stats.from)} to ${isoNice(bt.stats.to)}`, `CAGR ${tS(bt.stats.cagr)}, volatility ${tP(bt.stats.vol)}, worst drawdown ${tP(bt.stats.maxdd, 0)}`, "Yes: the names and the size were both chosen knowing the history"],
        ["2. Walk-forward", "Size and hedge recomputed at every month-end from data to that close, held the next month, costs charged, universe chosen point in time", `${isoNice(C.net.from)} to ${isoNice(C.net.to)}`, `CAGR ${tS(C.net.cagr)}, volatility ${tP(C.net.vol)}, worst drawdown ${tP(C.net.maxdd, 0)}, Sharpe ${fx(C.net.sharpe, 2)}`, "Only through the design: the rules and the limits were set in 2026"],
        ["3. Live paper", "The calls written to the hash-chained ledger before the next bar, marked as prices arrive", (L.first_effective || L.first_call) ? `from ${isoNice((L.first_effective || L.first_call).slice(0, 10))}` : "starts Nov 4, 2026", L.marked_days ? `${L.marked_days} trading day${L.marked_days === 1 ? "" : "s"} marked to ${isoNice(L.last_mark || T.asof)}: ${tS(L.total, 1)}${L.stats ? `, ${tS(L.stats.cagr)} annualized` : " (too short to annualize)"}` : "No day of marks yet", "No: every call is timestamped before its first day"]], 1);
      $("#tr-three-p").textContent = `A portfolio manager judges an analyst by calls made in advance, sized sensibly, and honest when wrong. These are three different records and they never share a chart. The backtest shows the rule with hindsight; the walk-forward record is the honest estimate; the live record is the only one that cannot have been fitted, and it ${L.first_effective ? `started ${isoNice(L.first_effective)}` : "starts with the first logged call"}.`;
    }
    // the walk-forward record
    const ev = (k) => { const c = W.curve[k]; return c && c.length ? "$" + fx(c[c.length - 1][1], 2) : "n/a"; };
    trackCurve($("#tr-curve"), W, ["call", "call_short", "hold", "qqq"], BUILD_CORE ? `Growth of $1 in the simulation, after costs: the rule ends at ${ev("call")}, the rule with the index short at ${ev("call_short")}, the book held in full at ${ev("hold")}, the Nasdaq-100 at ${ev("qqq")}` : `Walk-forward growth of $1, net of costs, point-in-time universe: the call ends at ${ev("call")}, the names with the short at ${ev("call_short")}, the book at 1.00x at ${ev("hold")}, the Nasdaq-100 at ${ev("qqq")}`);
    const LR = T.live_rule, CSm = W.policies.call_simple;
    if (BUILD_CORE) {            // v0.49: four rows, five columns, and what the comparison says
      const row = (k, n) => [polName(k), tS(n.cagr, 1), tP(n.vol, 0), fx(n.sharpe, 2), tP(n.maxdd, 0), tS(n.y2022, 0)];
      fillTable($("#tr-pol"), ["", "Return a year", "Volatility", "Sharpe ratio", "Worst loss", "2022"],
        ["call", "call_short", "hold"].filter((k) => W.policies[k]).map((k) => row(k, W.policies[k].net)).concat([row("qqq", Q)]), 1);
      $("#tr-pol-p").textContent = `Each month the rule sets the size from what was known at that month's close and holds it for the next month. Trading costs are charged. "The rule" holds the share the limits allow; "with the index short" holds all of it and shorts the Nasdaq-100. On average it held ${pct0(C.meta.avg_gross)} of full size. Against holding the book in full, the return fell from ${tS(Hd.net.cagr, 1)} a year to ${tS(C.net.cagr, 1)} and the worst loss fell from ${tP(Hd.net.maxdd, 0)} to ${tP(C.net.maxdd, 0)}. That trade is the product: smaller losses, at a cost.`;
    } else {
    policyTable($("#tr-pol"), W, "net");
    $("#tr-pol-p").textContent = `${LR ? `Since v0.40 the call is sized by the live rule itself (book.build: factor-model volatility, three tail models, the drawdown simulation), run at each of ${LR.months} month-ends on that year's point-in-time names${LR.fallbacks ? `; ${LR.fallbacks} early month${LR.fallbacks === 1 ? "" : "s"} with too little history used the simple limits` : ""}. The simpler stand-in it replaced is kept as a row: the live rule earned a Sharpe of ${fx(C.net.sharpe, 2)} against ${fx(CSm ? CSm.net.sharpe : NaN, 2)} for the stand-in, so the record now reads lower and is the honest one. Read with the short, the same rule earned ${fx(CS.net.sharpe, 2)}${(() => { const V = universeVerdict(T); return V && V.edgeIsNames ? `: sizing down protects, and on these names the short kept the return. That last part is the names beating the index (${V.alpha(V.pit)} by regression), not the hedge; the universe checks below${keptTag("universe")} test it off the list` : ": sizing down protects, the short keeps the return"; })()}. ` : ""}Each policy is decided at a month-end close from data to that close, frozen, and held through the next month. ${W.policies.call.meta ? `The call averaged ${xx(W.policies.call.meta.avg_gross)}; the hedged variant shorted ${tP(W.policies.call_short.meta.avg_short, 0)} of NAV on average${LR && fin(LR.high_end_below_full_size) ? `, with the names at ${xx(W.policies.call_short.meta.avg_gross)} on average: it is the high end of the menu as logged, every name at full size in ${LR.months - LR.fallbacks - LR.high_end_below_full_size} of ${LR.months - LR.fallbacks} months, and in the other ${LR.high_end_below_full_size} the largest row inside the ${xx(LR.total_gross_limit)} limit on long plus short, because full size would have taken a short above 100% of NAV` : ""}.` : ""} The book is held at equal weights, restored every day, and the size is held at its share of NAV every day; the trades that takes are counted in the turnover column and charged (v0.42.5: before, only each January's change of names and each change of size were). Costs: stocks ${SNAP38.cost.stock_bp} bp per dollar traded, futures ${SNAP38.cost.fut_bp} bp a trade plus ${SNAP38.cost.roll_bp_q} bp a quarter to roll, borrowing above 1.00x at cash plus ${fx(SNAP38.cost.borrow_spread * 1e4, 0)} bp. The "before costs" column shows what they take.`;
    }
    // v0.42.5: the restatement, published beside the record it changed
    const RS = T.restated, rp = $("#tr-restate-p"), rw = $("#tr-restate-w");
    if (rp && rw) { rp.hidden = !RS; rw.hidden = !RS; }
    if (RS && rp) {
      rp.textContent = `Restated ${isoNice(RS.date)} (${RS.version}), after an outside audit. Three things changed, and the table shows each policy before and after on the same prices (through ${isoNice(RS.asof)}). First, the equal-weight book is restored to its weights every day, and those trades were not charged; they are now, with the daily trades that hold the size at its share of NAV. Second, the hedged policy now shorts what the ledger would have logged (the smallest 5% step inside every limit) and not the exact minimum. Third, the modeled put is bought at the prior month-end close; before, its payoff included the move into its own purchase. ${RS.put ? `The put's variance cut across regimes was ${tP(RS.put.var_cut_min[0], 0)} to ${tP(RS.put.var_cut_max[0], 0)} and is ${tP(RS.put.var_cut_min[1], 0)} to ${tP(RS.put.var_cut_max[1], 0)}: the conclusion stands. ` : ""}Every earlier figure on this page is superseded by this table.${RS.revised ? ` Revised ${isoNice(RS.revised.date)} (${RS.revised.version}): a review of the backtest's arithmetic fixed five things (December's decision is sized on the names held from January; the hedge ratios divide by the same count as their covariance; the 10-year bond's duration; the weak-name short pays to trade; the simple limits' volatility forecast includes the decision day). The "after" columns are the revised numbers. Holding, the call and the call with the short each moved by less than ${fx(Math.max(RS.revised.head_sharpe_move, 0.001), 3)} of Sharpe ratio; no policy moved by more than ${fx(RS.revised.max_sharpe_move, 3)}, or by more than ${fx(Math.max(RS.revised.max_maxdd_move * 100, 0.1), 1)} points of worst drawdown.` : ""}${RS.revised2 && RS.revised2.policies.call ? ` Revised again ${isoNice(RS.revised2.date)} (${RS.revised2.version}), after a second outside audit: the record charged a change in the size of the names and the trades inside them as two sums, and they are one trade in each name, so a sale by one and a purchase by the other paid twice. Charged once, the call trades ${fx(RS.revised2.policies.call.turnover[1], 1)}x of the account a year (${fx(RS.revised2.policies.call.turnover[0], 1)}x as first counted) and its Sharpe ratio is ${fx(RS.revised2.policies.call.sharpe[1], 3)} (${fx(RS.revised2.policies.call.sharpe[0], 3)})${RS.revised2.policies.hold ? `; holding is ${fx(RS.revised2.policies.hold.sharpe[1], 3)} (${fx(RS.revised2.policies.hold.sharpe[0], 3)})` : ""}. Apart from the hedged row, no policy moved by more than ${fx(Math.max(RS.revised2.max_sharpe_move_unhedged, 0.001), 3)} of Sharpe ratio or ${fx(Math.max(RS.revised2.max_maxdd_move * 100, 0.1), 1)} points of worst drawdown.${RS.revised2.live_rule && fin(RS.revised2.live_rule.high_end_below_full_size) && RS.revised2.live_rule.high_end_below_full_size > 0 && RS.revised2.policies.call_short ? ` The hedged row changed for a second reason too. The engine limits long plus short to ${xx(RS.revised2.live_rule.total_gross_limit)}, and the menu had not checked it: in ${RS.revised2.live_rule.high_end_below_full_size} of ${RS.revised2.live_rule.months - RS.revised2.live_rule.fallbacks} months the record held every name at full size with a short above 100% of NAV, past that limit. In those months it now holds the largest row inside the limit, as the ledger would have logged. Its Sharpe ratio is ${fx(RS.revised2.policies.call_short.sharpe[1], 3)}; it was ${fx(RS.revised2.policies.call_short.sharpe[0], 3)}${RS.revised2.costs_only && fin(RS.revised2.costs_only.call_short) ? `, and ${fx(RS.revised2.costs_only.call_short, 3)} with the cost correction alone` : ""}.${RS.revised2.policies.hold && RS.revised2.policies.call_short.sharpe[1] < RS.revised2.policies.hold.sharpe[1] && RS.revised2.policies.call_short.sharpe[0] > RS.revised2.policies.hold.sharpe[0] ? ` Held to that limit, the hedged row is below holding the names (${fx(RS.revised2.policies.hold.sharpe[1], 3)}); before, it was above.` : ""}` : ""} The "after" columns are the latest numbers.` : ""}${RS.revised3 ? ` Revised a third time ${isoNice(RS.revised3.date)} (${RS.revised3.version}). ${RS.revised3.reason || ""} On the same prices the rule's Sharpe ratio moved from ${fx(RS.revised3.policies.call.sharpe[0], 3)} to ${fx(RS.revised3.policies.call.sharpe[1], 3)} and holding in full from ${fx(RS.revised3.policies.hold.sharpe[0], 3)} to ${fx(RS.revised3.policies.hold.sharpe[1], 3)}; no row's Sharpe ratio moved by more than ${fx(RS.revised3.max_sharpe_move, 3)}, and no worst loss by more than ${tP(RS.revised3.max_maxdd_move, 1)}.` : ""}${RS.revised4 ? ` Revised a fourth time ${isoNice(RS.revised4.date)} (${RS.revised4.version}). ${RS.revised4.reason || ""} On the same prices the rule's return a year moved from ${tS(RS.revised4.policies.call.cagr[0])} to ${tS(RS.revised4.policies.call.cagr[1])}, its Sharpe ratio from ${fx(RS.revised4.policies.call.sharpe[0], 3)} to ${fx(RS.revised4.policies.call.sharpe[1], 3)} and its worst loss from ${tP(RS.revised4.policies.call.maxdd[0], 1)} to ${tP(RS.revised4.policies.call.maxdd[1], 1)}; ${Math.abs(RS.revised4.policies.hold.cagr[1] - RS.revised4.policies.hold.cagr[0]) < 5e-5 ? "holding in full did not change" : `holding in full moved from ${tS(RS.revised4.policies.hold.cagr[0])} to ${tS(RS.revised4.policies.hold.cagr[1])}`}.` : ""}`;
      const rk = T_ORDER.filter((k) => RS.policies[k]);
      fillTable($("#tr-restate"), ["Policy", "Sharpe, before", "after", "CAGR, before", "after", "Worst drawdown, before", "after", "Turnover a year, before", "after"],
        rk.map((k) => { const r = RS.policies[k]; return [SNAP38.policy_name[k], fx(r.sharpe[0], 3), fx(r.sharpe[1], 3), tS(r.cagr[0]), tS(r.cagr[1]), tP(r.maxdd[0], 1), tP(r.maxdd[1], 1), fx(r.turnover[0], 1) + "x", fx(r.turnover[1], 1) + "x"]; }), 1);
    }
    renderUniverse(T);
    // survivorship
    const sv = T.survivorship, mem = T.members, yrs = Object.keys(mem).sort();
    const gapPts = sv.gap_cagr * 100, Hh = T.hindsight.policies.hold.net, Hp = W.policies.hold.net;
    const UVb = BUILD_CORE ? universeVerdict(T) : null;
    if (BUILD_CORE) $("#tr-surv-p").textContent = `The nine stocks are in the book because they did well, and a record built on winners flatters itself. To limit that, the simulation picks its nine each January from sixteen AI candidates, by trading volume, using only earlier data. That helps but does not cure it: the list of sixteen was written in 2026, so a company that failed never appears.${UVb && UVb.cutsDD ? ` The same rule run on baskets someone else chose (the Nasdaq-100, semiconductors, robotics and AI) cut the worst loss every time${UVb.callBeatsHold === 0 ? " and gave up return per unit of risk every time" : ""}.` : ""} Read this record as evidence about the rule, not about the stocks.`; else
    $("#tr-surv-p").textContent = `Today's nine names were not the obvious nine in 2018. The walk-forward record holds, each January, the nine names with the largest trailing-year dollar volume among sixteen AI buildout candidates, using only data before that January. Holding today's nine with hindsight grew ${tS(sv.hindsight_hold_cagr)} a year; the point-in-time nine grew ${tS(sv.pit_hold_cagr)}. ${Math.abs(gapPts) < 1 ? `The return gap is ${fx(Math.abs(gapPts), 1)} points a year, close to nothing: the rule kept picking the same leaders (Nvidia, Microsoft, Amazon, Meta, Alphabet and Tesla are in every year), and the semiconductor names it held instead of today's later arrivals (Intel, Micron, AMD) roughly offset each other. Hindsight here flatters the risk more than the return: the point-in-time book fell ${tP(Hp.maxdd, 0)} at worst against ${tP(Hh.maxdd, 0)}, and ${tS(Hp.y2022, 0)} in 2022 against ${tS(Hh.y2022, 0)}.` : `A gap of ${fx(gapPts, 1)} points a year that a backtest on today's names would have claimed as skill.`} The candidate list itself was chosen in 2026, so a company that failed, was delisted or was forgotten cannot appear: that residual bias remains, it points the same way, and the comparison above measures only the bias among the sixteen. The honest label for this record is a walk-forward rule on a retrospectively selected universe.`;
    fillTable($("#tr-mem"), ["Year", BUILD_CORE ? "The nine stocks the simulation held, chosen that January" : "The nine names held, chosen the January before"], yrs.map((y) => [y, mem[y].join(", ")]), 2);
    const H2 = T.hindsight;
    fillTable($("#tr-hind"), ["Policy, on today's nine (hindsight)", "CAGR, net", "Sharpe", "Max drawdown", "2022"], T_ORDER.filter((k) => H2.policies[k]).map((k) => { const n = H2.policies[k].net; return [({ call: "The call: the simple limits (the live rule is run on the point-in-time book only)", call_short: "Full size, the simple limits' Nasdaq-100 short" })[k] || SNAP38.policy_name[k], tS(n.cagr), fx(n.sharpe, 2), tP(n.maxdd, 0), tS(n.y2022, 0)]; }), 1);
    // sizing as the product
    const SP = T.sizing_path;
    if (SP && SP.length) {
      const pts = (k) => SP.map((r) => [Date.parse(r.date), r[k]]);
      xyChart($("#tr-lev"), { series: [{ name: "Realized volatility (annual)", color: "var(--bad)", width: 1.5, pts: pts("sigma") }, { name: "Vol target size", color: "var(--s2)", width: 1.5, pts: pts("vol_target") },
        { name: "Quarter-Kelly size", color: "var(--s3)", width: 1.2, pts: pts("kelly") }, { name: "The product (smaller of the two)", color: "var(--accent)", width: 2.5, pts: pts("product") }, { name: "The limits' size", color: "var(--muted)", width: 1.2, pts: pts("size") }],
        yfmt: (v) => fx(v, 2), xfmt: dateLabel, xticks: yearTicks(pts("sigma")[0][0], pts("sigma")[SP.length - 1][0]), label: "Leverage against realized volatility, month by month", height: 260, zero: true });
      const P = W.policies.product;
      $("#tr-lev-p").textContent = `The sizing rule a fund would run: target ${tP(0.20, 0)} volatility (size = 20% divided by realized volatility), capped by a quarter of the Kelly bet at the engine's assumed drift (cash plus 5% a year per unit of beta), with a hard stop: from a ${tP(0.15, 0)} drawdown the size is halved until the drawdown is back inside ${tP(0.10, 0)}. When volatility rises, both the vol target and the Kelly size fall with it, the first as one over volatility and the second as one over its square; the chart shows the leverage coming down in 2020 and 2022 as volatility rose. Walked forward with costs: CAGR ${tS(P.net.cagr)}, Sharpe ${fx(P.net.sharpe, 2)}, worst drawdown ${tP(P.net.maxdd, 0)}, 2022 ${tS(P.net.y2022, 0)}. The honest reading: the product is too small to be the book. It averaged ${xx(P.meta.avg_gross)} gross because a quarter of Kelly at a 5% premium is tiny when volatility is near 30% (full Kelly is the premium over the variance, about 0.5x; a quarter is about 0.13x before the beta scaling), so Kelly, not the vol target, binds almost every month. Its Sharpe (${fx(P.net.sharpe, 2)}) is close to the call's (${fx(W.policies.call.net.sharpe, 2)}): it is the same bet, smaller. What it shows is the shape (size falls as volatility rises, and the stop cuts in a drawdown); the fraction was set from the rule of thumb before the test and was not tuned to it.`;
    }
    // the weeks
    const wk = $("#tr-weeks"); wk.replaceChildren();
    (T.weeks || []).forEach((w) => {
      const keys = ["call", "call_short", "product", "bond30", "hold", "qqq"];
      const t = h("table", "rs-table");
      const box = h("div", "tablewrap"); box.append(t);
      const sec = h("div", "tr-week"); sec.append(h("h3", null, `${w.week}: ${isoNice(w.from)} to ${isoNice(w.to)}`), box);
      wk.append(sec);
      fillTable(t, ["Policy"].concat(w.days.map((d) => d.slice(5))).concat(["The week"]), keys.filter((k) => w.policies[k]).map((k) => [k === "qqq" ? "Nasdaq-100 (QQQ)" : SNAP38.policy_name[k]].concat(w.policies[k].daily.map((v) => tS(v, 1))).concat([tS(w.policies[k].week, 1)])), 1);
    });
    // the ledger
    const E = (T.ledger && T.ledger.entries) || [];
    renderLive(T);
    fillTable($("#tr-ledger"), ["#", "Written (UTC)", "Data through", "Governs from", "Size", "Binding limit", "Menu", "Hash"], E.map((e) => [String(e.seq), e.ts_utc.replace("T", " ").replace("Z", ""), isoNice(e.data_asof), (() => { const rs = restatedRow(e), d0 = (d) => isoNice(d).replace(/, \d{4}$/, ""); return rs ? `${isoNice(rs.governs)} · stored ${d0(rs.stored)}${rs.why ? `: ${rs.why}` : ""}` : isoNice(governsFrom(e) || e.effective_from); })(), xx(e.call.size), e.call.binding.replace(/_/g, " "),
      e.call.menu_low && e.call.menu_high ? `${xx(e.call.menu_low.gross)} unhedged to ${xx(e.call.menu_high.gross)} with ${tP(e.call.menu_high.short, 0)} short` : "", e.hash.slice(0, 12)]), 3);
    $("#tr-ledger-p").textContent = `Every call the engine makes is appended to ledger/calls.jsonl before the next bar and committed by the daily run, so git's history timestamps it twice. Each entry's SHA-256 hash covers its content and the previous entry's hash: editing or deleting any past line breaks every hash after it, and python -m buildout ledger verify says so. A call governs from the first trading day after it is written, never earlier. ${V ? (V.ok ? `Chain verified: ${V.entries} ${V.entries === 1 ? "entry" : "entries"}, head ${String(V.head).slice(0, 12)}.` : "The chain does not verify.") : ""}`;
    const btn = $("#tr-pdf"), note = $("#tr-pdf-note");
    if (btn && !btn._bound) { btn._bound = true; btn.addEventListener("click", () => saveTearsheet(btn, note)); }
  }

  function renderHedgeTest() {
    const T = T38(), tiles = $("#ht-tiles");
    if (!tiles) return;
    if (!T || !T.regimes) { tiles.replaceChildren(h("p", "empty", "The hedge study is not in this build" + (T && T.hedge_study_error ? `: ${T.hedge_study_error}` : "") + ".")); return; }
    const R = T.regimes.rows, find = (n) => R.find((r) => r.regime === n) || {};
    const A = T.alternatives, RW = T.regime_walk, BH = T.book_hedges;
    const cut = (v) => (fin(v) ? (v < 0 ? `added ${tP(-v, 0)} to` : `cut ${tP(v, 0)} of`) : "n/a");
    const lo = find("Inflation below 3%"), hi = find("Inflation above 3%"), e2 = find("2000 to 2020"), r22 = R.find((r) => /^2021 to/.test(r.regime)) || {};
    rsKpi(tiles, [
      [sgn2(lo.corr), "Stock-bond correlation, inflation below 3%", `${lo.months} months since ${T.regimes.from.slice(0, 4)}; a 30% bond ${cut(lo.var_cut_30)} stock variance`],
      [sgn2(hi.corr), "Stock-bond correlation, inflation above 3%", `${hi.months} months; the 30% bond ${cut(hi.var_cut_30)} stock variance: the hedge fails here`],
      [sgn2(r22.corr), r22.regime || "Since 2021", `${r22.months} months, two thirds of them with inflation above 3%: the 30% bond ${cut(r22.var_cut_30)} stock variance${fin(r22.var_cut_minvar) ? `; the best weight ${cut(r22.var_cut_minvar)} it` : ""}`],
      RW && RW.summary ? [tS(RW.summary.regime_switching.y2022, 0), "2022, regime-switching bond hedge", `book unhedged ${tS(RW.summary.book.y2022, 0)}; static 30% bond ${tS(RW.summary.static30.y2022, 0)}${keptTag("regime_walk")}`] : ["n/a", "Regime hedge", ""]]);
    const regRead = `Read it plainly: the bond hedged stocks from 2000 to 2020 (correlation ${sgn2(e2.corr)}) and whenever inflation was below 3%; it failed from 1962 to 1999 and whenever inflation was above 3% (${sgn2(hi.corr)}), where a 30% bond added risk. Since 2021 the correlation has been ${sgn2(r22.corr)}${r22.corr > 0 ? ", bonds falling with stocks," : ", but the bond has been volatile enough that"} and a 30% position ${cut(r22.var_cut_30)} stock variance${fin(r22.bond_in_selloffs) ? `; in the ${r22.selloffs} months the S&P fell more than 5% the bond returned ${tS(r22.bond_in_selloffs, 1)} on average` : ""}. TLT loses in the regime the book has been in.`;
    fillTable($("#ht-reg"), ["Regime", "Months", "Correlation", "Variance cut, 30% bond", "Variance cut, best bond weight", "Best weight", "Bond return in stock selloffs", "Selloff months"],
      R.map((r) => [r.regime, String(r.months), sgn2(r.corr), tS(r.var_cut_30, 0), tS(r.var_cut_minvar, 0), fx(Math.max(r.minvar_weight, 0), 2), tS(r.bond_in_selloffs, 1), String(r.selloffs)]), 1);
    $("#ht-reg-p").textContent = `Monthly, ${T.regimes.from} to ${T.regimes.to}: Shiller's S&P Composite with dividends against a 10-year Treasury (carry plus the price change of a par bond). Inflation direction compares CPI inflation with a year earlier; policy direction is the six-month change in the 3-month rate expected by the rate futures (since 1984), a proxy for whether the Fed is tightening or easing. A "selloff" is a month the S&P fell more than 5%. The 30% column is the old TLT rule: where it is negative, the hedge added risk. ${regRead}`;
    if (A) {
      const ks = Object.keys(A.labels);
      fillTable($("#ht-alt"), ["Regime", "Months", "Down months"].concat(ks.map((k) => A.labels[k])), A.rows.map((r) => [r.regime, String(r.months), String(r.down_months)].concat(ks.map((k) => { const x = r.h[k]; return k === "cash" ? "0.0%" : x && fin(x.down) ? `${tS(x.down, 1)} (cuts ${tP(Math.max(x.var_cut, 0), 0)})` : "n/a"; }))), 3);
      $("#ht-alt-p").textContent = `Monthly, ${A.from} to ${A.to}, on the futures record: each hedge's average return in the months the Nasdaq-100 future fell more than 3%, and in brackets the share of the Nasdaq-100's variance it removes at its best weight in that regime. The put is modeled (one month, 90% strike, bought at each month-end close and priced at that close's VIX times 1.25, so a fall before the purchase cannot pay it; no skew, no bid-ask), not traded; cash is cutting size, which removes risk one for one and pays nothing in a selloff. ${BH ? `On the book's own months (${BH.from} to ${BH.to}), a short basket of the three weakest AI names returned ${tS(BH.short_weak.down, 1)} in the book's ${BH.down_months} months down more than 5% (correlation with the book ${sgn2(BH.short_weak.corr)}), against ${tS(BH.long_bond.down, 1)} for the long bond; but the basket costs ${tS(BH.short_weak.mean_ann, 0)} a year to hold, because the weak names rose too.` : ""} ${(() => { const y = A.rows.find((r) => r.regime === "2022"), t = A.rows.find((r) => r.regime === "Policy tightening"), e = A.rows.find((r) => r.regime === "Policy easing"); if (!y || !t || !e) return ""; return `Where TLT loses: in tightening the long bond averaged ${tS(t.h.long_bond.down, 1)} in the Nasdaq-100's down months, against ${tS(e.h.long_bond.down, 1)} in easing, and in 2022 ${tS(y.h.long_bond.down, 1)}; the modeled put was ${tS(y.h.put.down, 1)} in 2022 and cut ${tP(Math.min(...A.rows.map((r) => r.h.put.var_cut)), 0)} to ${tP(Math.max(...A.rows.map((r) => r.h.put.var_cut)), 0)} of variance in every regime, at a premium. The 2-year note helped only in easing (it cut ${tP(e.h.ZT.var_cut, 0)} of variance there, ${tP(Math.max(t.h.ZT.var_cut, 0), 0)} in tightening); gold's down-month returns were small and it removed ${tP(Math.max(...A.rows.map((r) => r.h.GC.var_cut || 0)), 0)} of variance at most.`; })()}${keptNote("alternatives", "This study")}`;
    }
    if (RW && RW.summary) {
      const S = RW.summary;
      fillTable($("#ht-walk"), ["Policy, walked forward on the book's months", "Volatility", "Worst month", "Worst drawdown", "2022"], [["Book, unhedged", S.book], ["Static 30% long bond", S.static30], ["Bond weight chosen by regime", S.regime_switching]].map(([n, s]) => [n, tP(s.vol), tS(s.worst, 1), tP(s.maxdd, 0), tS(s.y2022, 0)]), 1);
      $("#ht-walk-p").textContent = `Each month-end the regime is read (inflation direction, policy direction) and the bond weight is set to the best weight in past months of the same regime only, from the long record before the decision, floored at zero. On average the weight was ${fx(RW.avg_weight, 2)} and it was zero in ${tP(RW.share_off, 0)} of months: the rule turns the bond hedge off in the regimes where it failed. ${S.regime_switching.y2022 > S.static30.y2022 ? `In 2022 it beat the static rule (${tS(S.regime_switching.y2022, 0)} against ${tS(S.static30.y2022, 0)}), ${Math.abs(S.regime_switching.y2022 - S.book.y2022) < 0.01 ? "but only by switching itself off: it matched the unhedged book" : "and the unhedged book"}.` : "In 2022 it did not beat the static rule."} Over the whole span its volatility (${tP(S.regime_switching.vol)}) and worst drawdown (${tP(S.regime_switching.maxdd, 0)}) were ${S.regime_switching.vol <= S.book.vol ? "slightly better than" : "no better than"} the unhedged book's (${tP(S.book.vol)}, ${tP(S.book.maxdd, 0)}): a regime rule avoids the bond's damage, it does not add protection. The Nasdaq-100 short still removes far more of this book's risk than any bond weight; the regime rule decides whether the bond belongs beside it.${keptNote("regime_walk", "This walk")}`;
    }
  }

  function renderHome() {
    const T = T38(), box = $("#hm-perf");
    if (!box) return;
    const N = typeof DX19 !== "undefined" && DX19 && DX19.now ? DX19.now : null, BC = N && typeof bookCall === "function" ? bookCall(N) : null;
    // v0.47: the headline is the call in force today (New York date). When the newest logged call has not started,
    // it is shown under it as "next", with the date it takes effect; before, the box showed the newest call under
    // the words "Today's call" a day early, and from 7 pm New York (midnight UTC) said it was already in force.
    const B = typeof B30 === "function" ? B30() : null, today = nyToday();
    const shown = BC && BC.decision, now = typeof decisionInForce === "function" ? decisionInForce(today) : null;
    const pending = !!(shown && shown.governs_from > today), head = pending && now ? now : shown;
    const day = (d) => isoNice(d).replace(/, \d{4}$/, "");
    $("#hm-call").textContent = head && head.call ? callWords(head.call)
      : BC && BC.menu ? `Hold ${xx(BC.menu.lo.gross)} of the book, or ${xx(BC.menu.hi.gross)} with ${pct0(BC.menu.hi.short)} of NAV short Nasdaq-100 futures.` : "The call is on the Today's call desk.";
    const bind = head && head.call && head.call.binding ? (B30_LIMIT_LC[head.call.binding] || head.call.binding.replace(/_/g, " ")) : BC ? BC.bindingName : null;
    const hc = head && head.call, bondOff = !(hc && hc.bond_hedge && hc.bond_hedge !== "off");
    // v0.47: why bonds are off is read from the logged call (bond_state), not written into the page
    const bstate = hc && typeof hc.bond_state === "string" && hc.bond_state ? hc.bond_state.replace(/_/g, " ") : null;
    const BSTATE = { amplifying: "stocks and bonds are moving together", neutral: "stocks and bonds show no clear relationship", hedging: "stocks and bonds are moving opposite" };
    const bondTxt = bondOff ? `The bond hedge is off${bstate ? `: the stock-bond state is ${bstate}${BSTATE[bstate] ? ` (${BSTATE[bstate]})` : ""}` : ": on the book's own days a long bond has not hedged it"}.`
      : `The bond hedge is on${hc && fin(hc.bond_ratio) ? ` at ${fx(hc.bond_ratio, 2)}x` : ""}${bstate ? `: the stock-bond state is ${bstate}` : " under its rule"}.`;
    const bindPlain = head && head.call && head.call.binding ? BRIEF_LIMIT[head.call.binding] : BC ? BRIEF_LIMIT[BC.binding] : null;
    if (BUILD_CORE) {            // v0.49: the brief's wording, and what the book is in one paragraph
      const dek = document.querySelector("#view-home .hm-dek");
      if (dek && BC) dek.textContent = `Microsoft, Amazon, Alphabet, Nvidia, Meta, Tesla, Broadcom, Oracle and SpaceX. Each trading day a rule sets how much of the book to hold and how to hedge it, so that a bad year stays inside a ${pctPlain(BC.B.limits.max_drawdown, 0)} loss limit. Every call is recorded before it takes effect.`;
      $("#hm-why").textContent = BC ? `${(bindPlain || "the tightest risk limit").replace(/^the /, "The ")} sets the size, not a market forecast. The Nasdaq-100 short is the call's only hedge.` : "";
    } else
    $("#hm-why").textContent = BC ? `${(bind || "the binding limit").replace(/^the /, "The ")} sets the size, measured on the nine names' own risk; the forecast has not earned the right to move it. The index short is the call's only hedge; beside it, as a reading: ${bondTxt.replace(/^The /, "the ")}` : "";
    const wh = $("#hm-when");
    if (wh && B) {
      const bits = head ? [`Decision ${head.id}`, `prices through ${day(head.data_asof)}`, head.governs_from > today ? `takes effect ${day(head.governs_from)}` : `in force since ${day(head.governs_from)}`]
        : ["Not yet in the ledger", `prices through ${day(B.asof)}`];
      wh.textContent = bits.join(" · ");
      wh.classList.remove("hm-stale");
      let nx = $("#hm-next");
      if (!nx) { nx = h("p", "hm-when hm-next"); nx.id = "hm-next"; wh.after(nx); }
      const c2 = pending && now && shown.call ? shown.call : null;
      nx.textContent = c2 && BUILD_CORE ? `Next, from ${day(shown.governs_from)}: ${c2.menu_low && c2.menu_high ? `${pct0(c2.menu_low.gross)} of full size, or all of it with a ${pct0(c2.menu_high.short)} short` : pct0(c2.size) + " of full size"}.` : c2 ? `Next: decision ${shown.id}, on prices through ${day(shown.data_asof)}: ${c2.menu_low && c2.menu_high ? `${xx(c2.menu_low.gross)} of the book, or ${xx(c2.menu_high.gross)} with ${pct0(c2.menu_high.short)} short` : xx(c2.size)}. Takes effect ${day(shown.governs_from)}.` : "";
      nx.hidden = !c2;
      // v0.55: a copy on its built-in snapshot says so across the top (boot.js staleNotice); it does not also name a
      // "newer" decision from the same old snapshot as if that one were current. The same notice now also carries
      // "the newest prices here are N business days old", on every page of both sites, so this line no longer does.
      const offline = LIVE.loaded === true && !LIVE.book;
      const behind = !offline && now && shown && now.seq > shown.seq ? `Superseded: decision ${now.id} has been in force since ${day(now.governs_from)}. The published site shows it.` : "";
      let bh = $("#hm-behind");
      if (!bh) { bh = h("p", "hm-behind"); bh.id = "hm-behind"; nx.after(bh); }
      bh.textContent = behind; bh.hidden = !behind;
      // v0.52: a call sized on part of a session says so where the call is stated (ledger.PARTIAL_SESSION, live.json)
      const FL = (T && T.live && Array.isArray(T.live.flagged) ? T.live.flagged : []).filter((x) => (shown && x.seq === shown.seq) || (head && x.seq === head.seq));
      let fg = $("#hm-flag");
      if (!fg) { fg = h("p", "hm-when hm-flag"); fg.id = "hm-flag"; bh.after(fg); }
      fg.textContent = FL.length ? `Entry ${FL[0].seq} is flagged: it was sized on prices written before the ${day(FL[0].data_asof)} session closed.${FL[0].whole && fin(FL[0].whole.size) ? ` The whole session gives ${tP(FL[0].whole.size, 1)} of full size${(FL[0].whole.bond_hedge || "off") !== (FL[0].bond_hedge || "off") ? `, and reads the bond hedge ${FL[0].whole.bond_hedge || "off"} where the entry logged ${FL[0].bond_hedge || "off"}` : ""}.` : ""} The Track record has the detail.` : "";
      fg.hidden = !FL.length;
    }
    const ct = $("#hm-contact");
    ct.replaceChildren();
    CONTACT.links.forEach(([k, u]) => { const a = h("a", null, k); a.href = u; a.target = "_blank"; a.rel = "noopener"; ct.append(a); });
    const btn = $("#hm-pdf"), note = $("#hm-pdf-note");
    if (btn && !btn._bound) { btn._bound = true; btn.addEventListener("click", () => saveTearsheet(btn, note)); }
    if (!T) { box.replaceChildren(h("p", "empty", "The track record is not in this build.")); return; }
    const W = T.pit, C = W.policies.call, Hd = W.policies.hold.net, Q = W.bench, L = T.live, E = (T.ledger && T.ledger.entries) || [];
    // v0.42.5: three cadences, three dates. One "data through" could not describe a daily call, a per-release record and a monthly model.
    // The summary's top line carries no date: the page is rebuilt every day, and the notice across the top
    // (staleNotice) speaks up when the prices are old or the day's files did not load. The call box below still
    // names the session each decision was sized on, which is a fact about the decision, not about the page.
    // Dec 13: the name left this line too, so on the summary the whole line is gone; the library still uses it.
    $(".hm-kicker").hidden = BUILD_CORE;
    if (!BUILD_CORE) $("#hm-asof").textContent = `Call on prices through ${B ? isoNice(B.asof) : "n/a"} · walk-forward record through ${isoNice(T.asof)}${typeof DX19 !== "undefined" && DX19 && DX19.end ? ` · monthly model through ${monthNice(String(DX19.end).slice(0, 7) + "-01")}` : ""}`;
    const fig = (v, k, note) => { const d = h("div"); d.append(h("dt", null, k), h("dd", null, v), h("p", null, note)); return d; };
    if (BUILD_CORE) {            // v0.49: the brief leads with what the rule is for (smaller losses), then what it costs
      const ht = $("#hm-figs-t");
      if (ht) ht.textContent = `How the rule would have done, ${isoNice(C.net.from).replace(/^(\w+) \d+, /, "$1 ")} to ${isoNice(C.net.to).replace(/^(\w+) \d+, /, "$1 ")}, after costs`;
      box.replaceChildren(
        fig(tP(C.net.maxdd, 0), "Worst loss, peak to trough", `the nine stocks held in full ${tP(Hd.maxdd, 0)}; Nasdaq-100 ${tP(Q.maxdd, 0)}`),
        fig(tS(C.net.y2022, 0), "In 2022", `held in full ${tS(Hd.y2022, 0)}; Nasdaq-100 ${tS(Q.y2022, 0)}`),
        fig(tS(C.net.cagr, 1), "Return a year", `held in full ${tS(Hd.cagr, 1)}; Nasdaq-100 ${tS(Q.cagr, 1)}. The rule held ${pct0(C.meta.avg_gross)} of full size on average`),
        fig(fx(C.net.sharpe, 2), "Return per unit of risk (Sharpe ratio)", `held in full ${fx(Hd.sharpe, 2)}; Nasdaq-100 ${fx(Q.sharpe, 2)}`),
        fig(String(L.calls || E.length || 0), "Live calls on record", L.marked_days ? `${tS(L.total, 1)} over ${L.marked_days} trading day${L.marked_days === 1 ? "" : "s"}, since ${isoNice(L.first_effective)}${coverageTxt(L) ? `; ${coverageTxt(L)}` : ""}` : "the live record starts now"));
      $("#hm-figs-note").textContent = "A simulation, not an account. Each month is sized using only what was known at the time, and trading costs are charged. The nine stocks were chosen knowing they had done well, so read the gap between the rule and holding in full, not the level of either.";
      const ct2 = $("#hm-curve-t");
      if (ct2) ct2.textContent = "Growth of $1 under the rule, held in full, and in the Nasdaq-100";
    } else {
      box.replaceChildren(
        fig(fx(C.net.sharpe, 2), "Sharpe ratio", `holding the book ${fx(Hd.sharpe, 2)}; Nasdaq-100 ${fx(Q.sharpe, 2)}; the names with the call's short ${fx(W.policies.call_short.net.sharpe, 2)}`),
        fig(tP(C.net.maxdd, 0), "Worst drawdown", `holding the book ${tP(Hd.maxdd, 0)}; Nasdaq-100 ${tP(Q.maxdd, 0)}`),
        fig(tS(C.net.y2022, 0), "In 2022", `holding the book ${tS(Hd.y2022, 0)}; Nasdaq-100 ${tS(Q.y2022, 0)}`),
        fig(tS(C.net.cagr, 1), "A year, compounded", `at ${xx(C.meta.avg_gross)} average exposure`),
        fig(String(L.calls || E.length || 0), "Live calls logged", L.marked_days ? `${L.marked_days} trading day${L.marked_days === 1 ? "" : "s"} marked: ${tS(L.total, 1)} since ${isoNice(L.first_effective)}` : E.length ? `hash-chained; the first governs from ${isoNice(governsFrom(E[0]))}` : "hash-chained; the record starts now"));
      $("#hm-figs-note").textContent = `Walk-forward, ${isoNice(C.net.from)} to ${isoNice(C.net.to)}: each month sized from data to that close and held the next month, costs charged, the nine names chosen point in time each January. The results of a model, not of an account. The backtest, with hindsight, is reported separately on the Track record.${T.restated ? ` Restated in v0.42.5 to charge the daily trades that hold the weights and the size, and to test the short as the ledger logs it: on prices through ${isoNice(T.restated.asof)} the call's Sharpe was ${fx(T.restated.policies.call.sharpe[0], 3)} and is ${fx(T.restated.policies.call.sharpe[1], 3)}; the names with the short was ${fx(T.restated.policies.call_short.sharpe[0], 3)} and is ${fx(T.restated.policies.call_short.sharpe[1], 3)}. The names come from a candidate list chosen today, so this is a walk-forward rule on a retrospectively selected universe.` : ""}`;
    }
    const cv = $("#hm-curve");
    const endv = (k) => { const c = W.curve[k]; return c && c.length ? "$" + fx(c[c.length - 1][1], 2) : "n/a"; };
    if (cv && !cv.childElementCount) trackCurve(cv, W, ["call", "hold", "qqq"], `Walk-forward growth of $1, net of costs, ${isoNice(C.net.from)} to ${isoNice(C.net.to)}: the call ends at ${endv("call")}, the book held at 1.00x at ${endv("hold")}, the Nasdaq-100 at ${endv("qqq")}`, 230);
    const R = (T.regimes && T.regimes.rows) || [], r21 = R.find((r) => /^2021 to/.test(r.regime)) || {}, hi = R.find((r) => r.regime === "Inflation above 3%") || {};
    const A = T.alternatives, puts = A ? A.rows.map((r) => r.h.put && r.h.put.var_cut).filter(fin) : [];
    const UV = universeVerdict(T);
    const items = [
      [sgn2(r21.corr), "Long Treasuries have stopped hedging", `Since 2021 stocks and bonds have moved together; a 30% bond position ${fin(r21.var_cut_30) && r21.var_cut_30 < 0 ? `added ${tP(-r21.var_cut_30, 0)} to` : "barely changed"} stock variance. Since 1962 bonds hedged below 3% inflation and failed above it (correlation ${sgn2(hi.corr)}).`, "#hedgetest", "Hedge test"],
      [`${tP(Hd.maxdd, 0)} to ${tP(C.net.maxdd, 0)}`, UV && UV.edgeIsNames ? "Sizing down protects, at a cost; the short's edge is the names beating the index" : "Sizing down protects; the short keeps the return",
        `Walked forward with the live rule, the call cut the worst drawdown from ${tP(Hd.maxdd, 0)} to ${tP(C.net.maxdd, 0)} but earned a Sharpe of ${fx(C.net.sharpe, 2)} against ${fx(Hd.sharpe, 2)} for holding. The names with the call's Nasdaq-100 short earned ${fx(W.policies.call_short.net.sharpe, 2)} with a ${tP(W.policies.call_short.net.maxdd, 0)} worst drawdown`
        + (UV && UV.edgeIsNames ? `. Run on index baskets someone else chose before 2018, the same rule cut the worst fall every time${UV.callBeatsHold === 0 ? " and gave up Sharpe ratio every time" : ""}: that part is the rule. The ${fx(W.policies.call_short.net.sharpe, 2)} is the nine names beating the index by ${UV.alpha(UV.pit).replace(/^\+/, "")}, which a list written in 2026 knew${UV.others.length ? `; ${UV.others.map((r) => `${UV.short(r)} ${r.vs_index.alpha_ann >= 0 ? "beat" : "lagged"} it by ${fx(Math.abs(r.vs_index.alpha_ann) * 100, 1)}%`).join(" and ")}` : ""}${keptOn("universe") ? ` (the universe checks, as of ${isoNice(T.kept.asof)})` : ""}.` : `: the hedge, not the cash, is the better way to take the limits.`), "#track", "Track record"],
      [puts.length ? `${tP(Math.min(...puts), 0)} to ${tP(Math.max(...puts), 0)}` : "n/a", "Puts held up in every regime", `A modeled one-month, 90% put on the Nasdaq-100, bought at each month-end close and priced from that close's VIX, removed that share of its variance in every inflation and policy regime since 2000, and, of the overlays that add to the book (bonds, 2-year notes, gold, puts), was the only one that paid in 2022; the call's own hedge, a Nasdaq-100 short, did more. It costs a premium; the bond's failure costs more. A model scenario (Black-Scholes at VIX x 1.25, no skew or bid-ask), not a traded result.`, "#hedgetest", "Hedge test"]];
    if (BUILD_CORE) {            // v0.49: three findings in plain words; the tests behind each are in the library
      items.length = 0;
      items.push([sgn2(r21.corr), "Bonds have stopped protecting stocks", `Since 2021 stocks and Treasuries have moved together (the figure is their correlation). A 30% bond position ${fin(r21.var_cut_30) && r21.var_cut_30 < 0 ? "added risk instead of removing it" : "barely reduced risk"}. In the long record, bonds protected stocks when inflation was under 3% and failed above it.`, "#hedgetest", "The hedge test, in the library"]);
      items.push([`${tP(Hd.maxdd, 0)} to ${tP(C.net.maxdd, 0)}`, "Holding less cuts the losses, and costs return", `The rule cut the worst loss from ${tP(Hd.maxdd, 0)} to ${tP(C.net.maxdd, 0)}. It also earned less per unit of risk than holding in full (${fx(C.net.sharpe, 2)} against ${fx(Hd.sharpe, 2)}). The protection has a price.`, "#track", "Track record"]);
      const CS = W.policies.call_short && W.policies.call_short.net;
      if (CS) items.push([fx(CS.sharpe, 2), "The index short works only if the stock picks do", `Holding all nine stocks and shorting the Nasdaq-100 scored best (${fx(CS.sharpe, 2)}, with a worst loss of ${tP(CS.maxdd, 0)})${UV && UV.edgeIsNames ? `. All of that edge is these nine beating the index by ${UV.alpha(UV.pit).replace(/^\+/, "").replace(/ \(t .*\)$/, "")}, and they were chosen in 2026 knowing they had` : ". That result depends on these nine stocks beating the index, and they were chosen knowing they had"}. Do not count on it repeating.`, "#track", "Track record"]);
    }
    const ol = $("#hm-find"); ol.replaceChildren();
    items.forEach(([big, t, p, href, lab]) => { const li = h("li"), a = h("a", null, lab); a.href = href; li.append(h("span", "hm-big", big), h("h3", null, t), h("p", null, p), a); ol.append(li); });
  }

  /* v0.51: WHAT THE RULE ADDS, AND WHETHER ITS LIMITS HELD (buildout/evaluate.py). Two sections after the
     simulation, drawn when the record carries the evaluation. The first compares the rule with a constant share of
     the book at the same average exposure, with intervals, and says in words whether the difference is
     distinguishable from zero. The second sets realized risk beside each limit. */
  function evalSection(id, label, title, after) {
    let sec = $("#" + id + "-s");
    if (sec) return sec;
    const view = $("#view-track"), anchor = view && view.querySelector(`section.section[aria-labelledby="${after}"]`);
    if (!anchor) return null;
    sec = h("section", "section");
    sec.id = id + "-s";
    sec.setAttribute("aria-labelledby", id + "-t");
    const head = h("div", "section-head"), h2 = h("h2", null, title);
    h2.id = id + "-t";
    head.append(h("p", "eyebrow", label), h2);
    const pr = h("p", "prose"); pr.id = id + "-p";
    const tw = h("div", "tablewrap"), tb = h("table", "data"); tb.id = id;
    tw.append(tb);
    const rd = h("p", "prose"); rd.id = id + "-read";
    sec.append(head, pr, tw, rd);
    anchor.after(sec);
    return sec;
  }
  const ciTxt = (o, f) => `${f(o.lo)} to ${f(o.hi)}`;
  function renderEvaluation() {
    const T = T38(), EV = T && T.evaluation;
    if (!EV || !EV.vs_matched || !EV.vs_matched.sharpe || !EV.calibration || !EV.calibration.vol) return;
    const made = !$("#tr-val-s");
    const V = EV.vs_matched, R = EV.rule, M = EV.matched, share = pct0(EV.share), pts = (v) => (Math.abs(v) < 0.0005 ? "0.0 pts" : `${v < 0 ? "\u2212" : "+"}${Math.abs(v * 100).toFixed(1)} pts`);
    const sgn = (v) => `${v < 0 ? "\u2212" : "+"}${Math.abs(v).toFixed(2)}`;
    // --- what the rule adds
    if (evalSection("tr-val", "The rule's value", "What the rule adds over simply holding less", "tr-wf-t")) {
      $("#tr-val-p").textContent = `Most of the gap between the rule and holding in full is that the rule held less. The fair comparison holds the rule's average share, ${share} of the book, every day with no timing. What is left is what moving the size around was worth.`;
      fillTable($("#tr-val"), ["", "Return a year", "Volatility", "Sharpe ratio", "Worst loss"], [
        ["The rule", tS(R.cagr, 1), tP(R.vol, 0), fx(R.sharpe, 2), tP(R.maxdd, 0)],
        [`A constant ${share} of the book`, tS(M.cagr, 1), tP(M.vol, 0), fx(M.sharpe, 2), tP(M.maxdd, 0)],
        ["Difference", pts(V.cagr.diff), pts(R.vol - M.vol), sgn(V.sharpe.diff), pts(V.maxdd.diff)],
        ["95% interval", ciTxt(V.cagr, pts), "", ciTxt(V.sharpe, sgn), "one history"]], 1);
      const dd = V.maxdd.diff, TM = EV.timing || {}, SH = EV.short_vs_hold;
      const ddTxt = dd < 0
        ? `The worst loss was ${Math.abs(dd * 100).toFixed(1)} points shallower in this history. ${V.maxdd.holds_when_resampled ? "It stays shallower when the same days are resampled in a different order." : `When the same days are resampled in a different order the two worst losses come out about the same (median difference ${pts(V.maxdd.resampled_median)}), so that advantage depends on how the sell-offs unfolded and should not be counted on.`}`
        : `The worst loss was ${Math.abs(dd * 100).toFixed(1)} points deeper.`;
      $("#tr-val-read").textContent = `${V.sharpe.distinguishable
        ? `The Sharpe difference of ${sgn(V.sharpe.diff)} is outside what chance alone produces: the timing ${V.sharpe.diff > 0 ? "added" : "cost"} return for the risk taken.`
        : `The Sharpe difference of ${sgn(V.sharpe.diff)} sits inside its interval, so it is not distinguishable from zero: the timing did not add return for the risk taken, and did not clearly cost it.`} It gave up ${Math.abs(V.cagr.diff * 100).toFixed(1)} points of return a year${V.cagr.lo < 0 && V.cagr.hi > 0 ? ", also inside its interval" : ""}. ${ddTxt}${fin(TM.corr_next_vol) ? ` The size ${TM.corr_next_vol < -0.1 ? "was smaller before volatile months" : TM.corr_next_vol > 0.1 ? "was larger before volatile months" : "did not anticipate volatile months"} (correlation ${sgn(TM.corr_next_vol)} with the next month's volatility)${fin(TM.corr_next_return) && TM.corr_next_return < -0.1 ? ` and also before good ones (${sgn(TM.corr_next_return)} with the next month's return), which is the cost` : ""}.` : ""}${SH && SH.sharpe ? ` The version with the index short is the same story against holding in full: ${sgn(SH.sharpe.diff)}, interval ${ciTxt(SH.sharpe, sgn)}.` : ""} Read plainly: the rule is risk control, not a source of return.`;
    }
    // --- did the limits hold
    const K = EV.calibration;
    if (evalSection("tr-cal", "The limits", "Did the limits hold, out of sample?", "tr-val-t")) {
      const share0 = (v) => (v === 0 ? "none" : tP(v, 1));
      $("#tr-cal-p").textContent = `The size is set so that three forecasts stay inside three limits. This is what happened afterward, over ${K.years.toFixed(1)} years of the simulation, in every one-year window (and every 21-day window for the bad month).`;
      const yes = (ok, t) => (ok ? "Yes" : "No") + (t ? ": " + t : "");
      fillTable($("#tr-cal"), ["Measure", "Limit", "Realized, typical", "Realized, worst", "Held?"], [
        ["Volatility, over a year", tP(K.vol.limit, 0), tP(K.vol.median_year, 0), tP(K.vol.worst_year, 0), yes(K.vol.held, K.vol.held ? "no window over" : `over in ${tP(K.vol.share_above, 0)} of windows`)],
        ["Loss in a bad month (average of the worst 5%)", tP(K.month.limit, 0), tP(K.month.realized, 0), `${tP(K.month.worst, 0)} (the single worst)`, yes(K.month.held, "the limit is on the average")],
        ["Loss in a bad year (peak to trough)", tP(K.drawdown.limit, 0), tP(K.drawdown.median_year, 0), tP(K.drawdown.worst_year, 0), yes(K.drawdown.held, K.drawdown.share_above === 0 ? "no window over" : `over in ${tP(K.drawdown.share_above, 0)} of windows, inside the one in twenty allowed`)]], 1);
      const U = K.budget_used;
      $("#tr-cal-read").textContent = `${K.held ? "All three limits held." : `${["None", "One", "Two"][K.held_count]} of the three held.`}${K.vol.held ? "" : ` Volatility ran over ${tP(K.vol.limit, 0)} in ${tP(K.vol.share_above, 0)} of one-year windows, reaching ${tP(K.vol.worst_year, 1)}${calEpisodes(K.vol)}. ${T.cadence && T.cadence.daily ? "The record sets the size once a month and the live call sets it every day; the next section sizes the same rule every day." : `The record sets the size once a month and the live call sets it every day, so the record cannot show whether the daily call would have stayed inside; until that is tested, read ${tP(K.vol.limit, 0)} as a target the rule has overshot by up to ${tP(K.vol.worst_year / K.vol.limit - 1, 0)}, not as a ceiling.`}`} At its worst the rule used ${pct0(U.vol)} of the volatility limit, ${pct0(U.month)} of the bad-month limit and ${pct0(U.drawdown)} of the bad-year limit. The sample is a strong market for these stocks, and a weaker one would use more. The windows overlap, so this is ${K.years.toFixed(0)} years of evidence, not ${K.drawdown.windows} independent tests.`;
    }
    // --- v0.53: the same rule sized at every close, which is how the live call is made (evaluate.cadence)
    const CD = T.cadence;
    if (CD && CD.daily && CD.monthly && CD.daily.calibration && CD.daily.calibration.vol && evalSection("tr-cad", "The cadence", "Does it hold when the rule is sized every day?", "tr-cal-t")) {
      const Dy = CD.daily, Mo = CD.monthly, kd = Dy.calibration, km = Mo.calibration, V2 = CD.daily_vs_monthly || {}, RW = CD.rework || {};
      const over = (k) => (k.vol.share_above === 0 ? "none" : tP(k.vol.share_above, k.vol.share_above < 0.01 ? 1 : 0));
      const turns = (v) => (fin(v) ? `${v.toFixed(1)}x NAV` : "n/a");
      $("#tr-cad-p").textContent = `The record above sets the size once a month and holds it. The live call sets it at every close. This is the same rule, the same days and the same costs, sized both ways${Dy.days_fell_back ? ` (on ${Dy.days_fell_back} days the daily rule could not size and the monthly size was held)` : ""}.`;
      fillTable($("#tr-cad"), ["Sized", "Volatility, worst year", `Windows over ${tP(kd.vol.limit, 0)}`, "Bad month (worst 5%)", "Worst fall in a year", "Return a year", "Sharpe ratio", "Trading a year"], [
        ["Once a month (the record)", tP(km.vol.worst_year, 1), over(km), tP(km.month.realized, 1), tP(km.drawdown.worst_year, 1), tS(Mo.cagr, 1), fx(Mo.sharpe, 2), turns(Mo.turnover_yr)],
        ["Every day (the live call)", tP(kd.vol.worst_year, 1), over(kd), tP(kd.month.realized, 1), tP(kd.drawdown.worst_year, 1), tS(Dy.cagr, 1), fx(Dy.sharpe, 2), turns(Dy.turnover_yr)]], 1);
      const volRead = RW.due
        ? `Sizing every day does not bring volatility inside: it was over ${tP(kd.vol.limit, 0)} in ${over(kd)} of one-year windows, at worst ${tP(kd.vol.worst_year, 1)}${calEpisodes(kd.vol)}. A limit exceeded in more than one window in twenty is due for rework, and this one is.${CD.buffer && CD.buffer.size_multiple < 1 ? ` Every size ${tP(1 - CD.buffer.size_multiple, 0)} smaller would have kept every window inside. That number is read off this sample after the fact: a place to start a test, not a setting.` : ""}`
        : kd.vol.share_above === 0
          ? `Sized every day, the rule kept volatility inside ${tP(kd.vol.limit, 0)} in every one-year window (worst ${tP(kd.vol.worst_year, 1)}).${RW.monthly_due ? " The overshoot in the monthly record comes from holding a size for a month while volatility rises, not from the rule." : ""}`
          : `Sized every day, volatility was over ${tP(kd.vol.limit, 0)} in ${over(kd)} of one-year windows, at worst ${tP(kd.vol.worst_year, 1)}${calEpisodes(kd.vol)}: inside the one window in twenty this page allows before a limit is reworked${RW.monthly_due ? ", where the monthly record is outside it" : ""}. Read ${tP(kd.vol.limit, 0)} as a target that has been overshot by up to ${tP(kd.vol.worst_year / kd.vol.limit - 1, 0)}, not as a ceiling.`;
      const costRead = V2.cagr ? ` Daily sizing traded ${turns(Dy.turnover_yr)} a year against ${turns(Mo.turnover_yr)} and returned ${tS(Dy.cagr, 1)} a year against ${tS(Mo.cagr, 1)} after costs (difference ${pts(V2.cagr.diff)}, 95% interval ${ciTxt(V2.cagr, pts)}); the Sharpe ratio moved by ${sgn(V2.sharpe.diff)} (interval ${ciTxt(V2.sharpe, sgn)})${V2.sharpe.distinguishable ? "" : ", not distinguishable from zero"}.` : "";
      $("#tr-cad-read").textContent = `${volRead}${costRead} The headline record on this page stays the monthly one until the daily one has been published for a while; they are the same rule.`;
      // the size each version held: the monthly one moves in steps, the daily one moves with the risk
      if (Array.isArray(CD.sizes) && CD.sizes.length > 50) {
        let fig = $("#tr-cad-fig");
        if (!fig) {
          fig = h("figure", "panel chart"); fig.id = "tr-cad-fig"; fig.style.margin = "0";
          const box = h("div", "svgbox"); box.id = "tr-cad-chart";
          const cap = h("p", "prose"); cap.id = "tr-cad-cap";
          fig.append(box);
          $("#tr-cad-read").after(fig, cap);
        }
        const P = (i) => CD.sizes.map((r) => [Date.parse(r[0]), r[i]]);
        xyChart($("#tr-cad-chart"), { series: [{ name: "Sized once a month", color: "var(--muted)", width: 1.4, pts: P(1) }, { name: "Sized every day", color: "var(--accent)", width: 1.8, pts: P(2) }],
          yfmt: (v) => tP(v, 0), xfmt: dateLabel, xticks: yearTicks(P(1)[0][0], P(1)[CD.sizes.length - 1][0]), label: "Share of full size held, session by session", height: 260, zero: true });
        const G = CD.largest_gap;
        $("#tr-cad-cap").textContent = `The share of full size each version held. The monthly one moves in steps at each month-end; the daily one moves with the risk in between.${G && fin(G.monthly) ? ` They were furthest apart on ${isoNice(G.date)}: ${tP(G.monthly, 0)} held by the monthly version, ${tP(G.daily, 0)} by the daily one.` : ""}`;
      }
    }
    // the list of sections beside the page was drawn before these existed
    if (made && $("#tr-val-s") && typeof railFor === "function" && $("#view-track") && !$("#view-track").hidden) { try { railFor("track"); } catch (e) { /* the rail is a convenience */ } }
  }



  // v0.52: on how many closes was a call logged? live.json counts the sessions since the first entry was written and
  // lists the ones with no entry. Short form for a tile, long form (with the dates) for the live record's paragraph.
  function coverageTxt(L, long) {
    const c = L && L.coverage;
    if (!c || !Number.isFinite(c.sessions) || !c.sessions) return "";
    const short = `a call on ${c.called} of ${c.sessions} closes`;
    if (!long) return short;
    const m = Array.isArray(c.missed) ? c.missed : [];
    if (!m.length) return `A call was logged on every one of the ${c.sessions} closes since ${isoNice(c.from)}. `;
    const shown = m.slice(0, 8).map((d) => isoNice(d).replace(/, \d{4}$/, "")).join(", ");
    return `A call was logged on ${c.called} of the ${c.sessions} closes since ${isoNice(c.from)}; none on ${shown}${m.length > 8 ? ` and ${m.length - 8} more` : ""}. On those days the call before stayed in force and is marked as usual; why each was missed is in the failure log on the Memos desk. `;
  }

  // v0.52: when the volatility limit was exceeded: the one-year windows ending in these months (evaluate._runs)
  function calEpisodes(v) {
    const e = (v && Array.isArray(v.episodes) ? v.episodes : []).slice().sort((a, b) => (a.from < b.from ? -1 : 1)).slice(0, 4);
    if (!e.length) return "";
    const mon = (iso) => isoNice(iso).replace(/ \d+,/, "");
    return `, in the windows ending ${e.map((x) => (mon(x.from) === mon(x.to) ? mon(x.from) : `${mon(x.from)} to ${mon(x.to)}`)).join("; ")}`;
  }

  // v0.52: ledger entries sized on part of a session (ledger.PARTIAL_SESSION), and what the whole session gives
  function flaggedTxt(L) {
    const f = L && Array.isArray(L.flagged) ? L.flagged : [];
    return f.map((x) => {
      const w = x.whole && Number.isFinite(x.whole.size) ? ` On the whole session the same engine gives ${tP(x.whole.size, 1)} of full size with the bond hedge ${x.whole.bond_hedge || "off"} (logged: ${tP(x.size, 1)}, bond hedge ${x.bond_hedge || "off"}).` : " What the whole session gives is computed by the next daily run.";
      return `Entry ${x.seq} is flagged: it was ${x.why}.${w} It stays in the ledger as written. `;
    }).join("");
  }
