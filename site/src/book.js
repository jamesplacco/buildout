  /* =====================================================================================
     v0.30: THE BOOK, SIZED AND MEASURED. The nine names on their own daily prices (buildout/book.py): factor
     exposures to external factors, ex-ante risk and its split, one-month expected shortfall three ways, the size each
     limit allows and the binding one, the Nasdaq-100 hedge that keeps every name, hedges tested out of sample on the
     book's own days, stress, correlation under one definition, liquidity. Reads SNAP30 (scripts/snapshot_v30.py).
     bookCall() is the one size the Desk shows: the decision engine's baseline, cut to the binding book limit.
     ===================================================================================== */
  const B30 = () => (typeof SNAP30 !== "undefined" && SNAP30 && SNAP30.book && SNAP30.book.sizes) ? SNAP30.book : null;
  const b30P = (v, d = 1) => (fin(v) ? pctPlain(v, d) : "n/a");
  const b30S = (v, d = 1) => (fin(v) ? pct(v, d) : "n/a");
  const B30_LIMIT = { es_budget: "Expected-shortfall budget", vol_target: "Volatility target", drawdown_cap: "One-year drawdown cap", gross_cap: "Long exposure cap" };
  const B30_LIMIT_LC = { es_budget: "the expected-shortfall budget", vol_target: "the volatility target", drawdown_cap: "the drawdown cap", gross_cap: "the long exposure cap" };
  // v0.48: which limit a menu row failed, in words, from the evaluator's own list (buildout/limits.py)
  const B30_CHECK = { es95: "the expected-shortfall budget", vol: "the volatility target", drawdown95: "the drawdown cap", long: "the long exposure cap", gross_total: "the total gross limit" };
  const B30_FAILED = (r) => { const c = r.constraints || {}, f = (c.failed || []).concat(c.unchecked || []); return f.length ? f.map((k) => B30_CHECK[k] || k).join(" and ") : "a limit"; };
  const B30_POLICY = { none: "No hedge", nasdaq_beta: "Short Nasdaq-100 at the measured beta", nasdaq_and_semis: "Short Nasdaq-100 and semis at the measured betas",
    bond_when_it_hedges: "Long 20-year bond, only when its correlation says it hedges", bond_static_30: "Long 20-year bond, 30% always (the TLT 0.3x rule)" };

  // the one call: the decision engine's size (its baseline while the gate is shut), cut to the tightest book limit
  // v0.42.5: one decision on every surface. The decision is the ledger's entry for this data date: the unhedged
  // size, and full size with the smallest Nasdaq-100 short in 5% steps inside every limit. Home, the Desk, search,
  // the ticket and the live record all quote that entry, by its id. The frontier supplies each row's risk figures
  // and, until the day's entry is written, the menu itself. The exact minimum short (keep_names_hedge) is a detail
  // beside the logged row, never in its place: v0.39.1 put the exact figure in the menu, and Home then said 84%
  // while the ledger had logged 85%. If the engine, rerun on the same date, now computes a different row (a
  // revised input, or the tolerance removed in v0.42.5), the logged row stands and the difference is stated.
  function bookCall(N) {
    const B = B30();
    if (!B || !N || !fin(N.exposure)) return null;
    const size = Math.min(N.exposure, B.size);
    const k = B.keep_names_hedge || {};
    const FR = (B.frontier || []).filter((r) => r.meets);                   // v0.32: the menu, from the smallest gross to full size
    const dec = decisionFor(B.asof), c = dec && dec.call && dec.call.menu_low && dec.call.menu_high ? dec.call : null;
    const near = (r, m) => r && Math.abs(r.gross - m.gross) < 5e-3 && Math.abs((r.short || 0) - (m.short || 0)) < 1e-9;
    const row = (m, r) => (near(r, m) ? { ...r, gross: m.gross, short: m.short } : { gross: m.gross, short: m.short, meets: true, logged_only: true });
    const lo = c ? row(c.menu_low, FR[0]) : FR[0] || null, hi = c ? row(c.menu_high, FR[FR.length - 1]) : FR[FR.length - 1] || null;
    const full = hi && Math.abs(hi.gross - 1) < 1e-9, eng = FR.length ? FR[FR.length - 1] : null;
    const exact = k.meets_all && fin(k.short_nasdaq_frac) ? k.short_nasdaq_frac : null;
    return { B, size, engine: N.exposure, cut: size < N.exposure - 1e-9, binding: B.binding, bindingName: B30_LIMIT_LC[B.binding] || B.binding,
      breaches: ["es_budget", "vol_target", "drawdown_cap"].filter((x) => B.sizes[x] < 1 - 1e-9).length,
      keep: full ? hi.short : exact, keepExact: exact,
      recomputed: c && eng && Math.abs(eng.gross - 1) < 1e-9 && Math.abs(eng.short - c.menu_high.short) > 1e-9 ? eng.short : null,
      decision: dec,
      menu: lo && hi ? { lo, hi, n: FR.length } : null };
  }
  // v0.47: the date a call governs from. The ledger stores effective_from as written; where the engine has restated
  // the date a call actually governs (the entry's own governs_from, or the list the daily run publishes in
  // data/live.json as restated: [{ seq, effective_from, governs_from }]), that date is used. Every surface reads
  // the date through this one function.
  function governsFrom(e) {
    if (!e) return null;
    if (isoOk(e.governs_from)) return e.governs_from.slice(0, 10);
    const R = typeof SNAP38 !== "undefined" && SNAP38 && SNAP38.live && Array.isArray(SNAP38.live.restated) ? SNAP38.live.restated : [];
    const r = R.find((x) => x && x.seq === e.seq && isoOk(x.governs_from));
    return r ? r.governs_from.slice(0, 10) : (isoOk(e.effective_from) ? e.effective_from.slice(0, 10) : null);
  }
  // the daily run's note on an entry whose governing date differs from the date stored with it (data/live.json restated), or null
  function restatedRow(e) {
    const R = typeof SNAP38 !== "undefined" && SNAP38 && SNAP38.live && Array.isArray(SNAP38.live.restated) ? SNAP38.live.restated : [];
    const g = governsFrom(e);
    const r = e ? R.find((x) => x && x.seq === e.seq) : null;
    return e && g && isoOk(e.effective_from) && g !== e.effective_from.slice(0, 10) ? { stored: e.effective_from.slice(0, 10), governs: g, why: (r && typeof r.why === "string" && r.why) || (typeof e.governs_why === "string" ? e.governs_why : "") } : null;
  }
  const ledgerEntries = () => (typeof SNAP38 !== "undefined" && SNAP38 && SNAP38.ledger && Array.isArray(SNAP38.ledger.entries) ? SNAP38.ledger.entries : []);
  const decisionOf = (e) => (e ? { id: `${e.seq}-${String(e.hash || "").slice(0, 8)}`, seq: e.seq, effective_from: e.effective_from, governs_from: governsFrom(e), ts_utc: e.ts_utc, data_asof: e.data_asof, call: e.call } : null);
  // the ledger entry that recorded the call made on this data date: its number and the head of its hash name the decision
  function decisionFor(asof) {
    return decisionOf(ledgerEntries().filter((x) => x.data_asof === asof).pop());
  }
  // the call that governs a given day (a New York date): the newest entry whose governing date has come
  function decisionInForce(today) {
    const t = today || nyToday();
    const ok = ledgerEntries().filter((x) => { const g = governsFrom(x); return g && g <= t; })
      .sort((a, b) => { const ga = governsFrom(a), gb = governsFrom(b); return ga === gb ? a.seq - b.seq : ga < gb ? -1 : 1; });
    return decisionOf(ok.pop());
  }
  // a logged call in words: the unhedged size and the full-size alternative with its short, as the ledger holds them.
  // v0.56: the bond hedge is no longer said with the call. The ledger still records the reading (bond_hedge,
  // bond_state, bond_ratio); the hedge order under Book risk says what it is worth and why it left.
  // v0.49: the brief's words for the limits and for the call. A reader who knows finance but not this engine reads
  // "53% of full size" faster than "0.53x of the book", and "the bad-year loss limit" faster than "the drawdown cap".
  const BRIEF_LIMIT = { es_budget: "the bad-month loss limit", vol_target: "the volatility limit", drawdown_cap: "the bad-year loss limit", gross_cap: "the leverage limit" };
  function callPlain(c) {
    if (!c) return "";
    return c.menu_low && c.menu_high
      ? `Hold ${pct0(c.menu_low.gross)} of full size${c.menu_low.short ? ` with a ${pct0(c.menu_low.short)} Nasdaq-100 short` : ""}, or hold ${c.menu_high.gross >= 1 - 1e-9 ? "all of it" : pct0(c.menu_high.gross)} and short Nasdaq-100 futures worth ${pct0(c.menu_high.short)} of NAV.`
      : `Hold ${pct0(c.size)} of full size.`;
  }
  function callWords(c) {
    if (!c) return "";
    if (BUILD_CORE) return callPlain(c);
    return c.menu_low && c.menu_high ? `Hold ${xx(c.menu_low.gross)} of the book, or ${xx(c.menu_high.gross)} with ${pct0(c.menu_high.short)} of NAV short Nasdaq-100 futures.` : `Hold ${xx(c.size)} of the book.`;
  }
  // v0.44: how sure is the size. The drawdown cap binds and comes from one model; this shows the same number under
  // other defensible models (sensitivity.py), what the walk-forward did against the cap (track.window_drawdowns),
  // and the size with one setting changed at a time. It never changes the call.
  function renderSensitivity(B) {
    const sec = $("#bk-sens-s"), S = B && B.sensitivity && !B.sensitivity.failed && B.sensitivity.models && Array.isArray(B.sensitivity.models.rows) && Array.isArray(B.sensitivity.settings) ? B.sensitivity : null;
    if (!sec) return;
    sec.hidden = !S;
    if (!S) return;
    const M = S.models, by = Object.fromEntries(M.rows.map((r) => [r.key, r])), cap = M.cap, eng = by.gbm;
    const sg = (v) => (Math.abs(v) < 0.005 ? "within 0.01x" : (v > 0 ? "+" : MINUS) + fx(Math.abs(v), 2) + "x");
    const U = typeof SNAP38 !== "undefined" && SNAP38 && SNAP38.universe && Array.isArray(SNAP38.universe.rows) ? SNAP38.universe.rows.filter((r) => r.cap_check && r.cap_check.call && r.cap_check.call.windows) : [];
    const pit = U.find((r) => r.key === "pit"), cc = pit ? pit.cap_check.call : null;
    const shape = M.rows.filter((r) => r.kind === "shape" && r.key !== "gbm"), low = shape.reduce((a, r) => (r.size < a.size ? r : a), shape[0]);
    const same = S.asof === B.asof;
    $("#bk-sens-p").textContent = `The size is ${xx(B.size)} because the drawdown cap binds, and that number comes from one model: constant volatility, normal shocks, an assumed drift. It is solved to four decimals, which is precision about the arithmetic. Below: the same number under other models, ${same ? `on the same book and date (${isoNice(S.asof)})` : `as last computed, on the book of ${isoNice(S.asof)}, when the size was ${xx(S.size)}`}; what the cap did when the rule was walked forward; and the size with one setting changed at a time. None of it changes the call.${S.mismatch ? ` Note: ${S.mismatch}.` : ""}`;
    rsKpi($("#bk-sens-tiles"), [
      [xx(eng.size), same ? "The engine's size" : `The engine's size on ${isoNice(S.asof)}`, `a bad year at this size: ${pctPlain(eng.dd_at_size, 0)} down, the cap`],
      [`${xx(M.shape_range[0])} to ${xx(M.shape_range[1])}`, "Across models of the shocks", `lowest: ${low.label.toLowerCase()}`],
      [`${xx(M.seeds.min)} to ${xx(M.seeds.max)}`, "From the random draws alone", `${M.seeds.n} seeds of the engine's own model; one standard deviation ${fx(M.seeds.sd, 3)}x`],
      cc ? [`${cc.breaches} of ${cc.windows}`, "One-year windows past the cap", `the call on the nine names, walked forward from ${cc.first.slice(0, 4)}; worst year ${pctPlain(cc.worst, 1)} down${typeof keptTag === "function" ? keptTag("universe") : ""}`] : [xx(M.all_range[0]), "At the worst year's volatility", "the lowest size in the table"]]);
    fillTable($("#bk-sens-m"), ["Model and what changes", "A bad year at 1.00x", `At ${xx(S.size)}`, `Size inside ${pctPlain(cap, 0)}`, "Against the engine"],
      M.rows.map((r) => [r.label, pctPlain(r.dd_full, 0), pctPlain(r.dd_at_size, 1), xx(r.size), r.key === "gbm" ? "" : sg(r.d_size)]), 1);
    document.querySelectorAll("#bk-sens-m tbody tr").forEach((tr, i) => { const sm = document.createElement("small"); sm.textContent = M.rows[i].what; tr.firstElementChild.append(sm); });
    const cl = by.clustered, st = by.student_t, bl = by.blocks, np = by.no_premium, vn = by.vol_now, vw = by.vol_worst;
    const small = (r) => Math.abs(r.d_size) < 0.015;
    $("#bk-sens-mn").textContent = `A bad year is the 95th percentile of the worst peak-to-trough fall over one year, ${M.paths.toLocaleString()} simulated years each. `
      + (st && bl && small(st) && small(bl) ? `The shape of the tail hardly matters over a year: fat-tailed shocks, and the book's own days redrawn in runs, each leave the size within ${fx(Math.max(Math.abs(st.d_size), Math.abs(bl.d_size), 0.01), 2)}x of the engine's. ` : `Fat-tailed shocks give ${xx(st.size)} and the book's own days in runs ${xx(bl.size)}, against ${xx(eng.size)}. `)
      + (cl ? `What matters is volatility that moves. When each day's variance follows the last day's move, a bad year at the call's size is ${pctPlain(cl.dd_at_size, 0)} down, not ${pctPlain(cap, 0)}, and the cap allows ${xx(cl.size)}. ` : "")
      + (np ? `The assumed equity premium is worth ${fx(Math.abs(np.d_size), 2)}x of size. ` : "")
      + (vn ? `At the last weeks' volatility the cap allows ${xx(vn.size)}` : "") + (vw ? `${vn ? "; at" : "At"} the book's worst year's, ${xx(vw.size)}. ` : vn ? ". " : "")
      + `The random draws alone move the engine's own answer between ${xx(M.seeds.min)} and ${xx(M.seeds.max)}, so the third and fourth decimals of the size carry no information.`;
    const cp = $("#bk-sens-cp");
    if (cp) cp.hidden = !U.length;
    if (U.length) {
      const short = (l) => l.replace(/ \(.*$/, "").replace(/^The /, "the ").replace(/^Candidates /, "candidates ").replace(/^Semiconductors$/, "semiconductors").replace(/^Robotics and AI$/, "robotics and AI");
      const sh = (c) => (c && c.windows ? pctPlain(c.share, 0) : "n/a");
      fillTable($("#bk-sens-c"), ["Universe", "One-year windows", "The call: fell more than " + pctPlain(cap, 0), "Share", "Separate stretches", "Worst window", "Holding at full size: share", "Full size with the short: share"],
        U.map((r) => { const c = r.cap_check.call; return [r.label, String(c.windows), String(c.breaches), pctPlain(c.share, 0), String(c.episodes), pctPlain(c.worst, 1), sh(r.cap_check.hold), sh(r.cap_check.call_short)]; }), 1);
      const over = U.filter((r) => r.cap_check.call.share > 0.05 + 1e-9), any = U.filter((r) => r.cap_check.call.breaches > 0), yrs = cc ? cc.years : U[0].cap_check.call.years;
      const far = U.reduce((a, r) => (r.cap_check.call.worst > a.cap_check.call.worst ? r : a), U[0]);
      const hs = U.map((r) => r.cap_check.hold).filter((c) => c && c.windows).map((c) => c.share), ss = U.filter((r) => r.cap_check.call_short && r.cap_check.call_short.share > 0.05 + 1e-9);
      $("#bk-sens-cn").textContent = `Each window is the year after a month-end, with the rule re-sizing every month inside it. If the model were right, about one window in twenty would fall further than the cap. The windows overlap: this is about ${fx(yrs, 0)} years of history, so one bad stretch fills many windows and the count of stretches is the honest sample. `
        + (cc ? `On the nine names the call's worst year was ${pctPlain(cc.worst, 1)} down, ${cc.breaches ? "past" : "inside"} the cap${cc.breaches ? "" : ` by ${fx((cap - cc.worst) * 100, 1)} points`}. ` : "")
        + (any.length ? `It went past the cap on ${any.length} of ${U.length} universes (${any.map((r) => `${short(r.label)}: ${r.cap_check.call.breaches} windows in ${r.cap_check.call.episodes} stretch${r.cap_check.call.episodes === 1 ? "" : "es"}, worst ${pctPlain(r.cap_check.call.worst, 1)}`).join("; ")})${over.length ? `, and more often than one window in twenty on ${over.length}` : ", on none more often than one window in twenty"}. ` : `It went past the cap on none of the ${U.length} universes. `)
        + `The furthest it fell in any year was ${pctPlain(far.cap_check.call.worst, 1)} (${short(far.label)}). `
        + (hs.length ? `Holding at full size went past the cap in ${pctPlain(Math.min(...hs), 0)} to ${pctPlain(Math.max(...hs), 0)} of windows. ` : "")
        + (ss.length ? `Full size with the Nasdaq-100 short went past the cap in more than one window in twenty on ${ss.map((r) => `${short(r.label)} (${pctPlain(r.cap_check.call_short.share, 0)})`).join(" and ")}, so the short stood in for cutting size only on the names and on the index itself. ` : "")
        + `This is not the test the table above runs: there the size is held for the whole year, here the rule changes it every month. About ${fx(yrs, 0)} years with a few bad stretches cannot confirm a 1-in-20 number; they can only fail to contradict it. The cap is a modeled percentile, not a stop.`;
    }
    const rows = [], others = ["es_budget", "vol_target", "drawdown_cap"].filter((k) => k !== S.binding).map((k) => S.sizes[k]).filter((v) => isFinite(v));
    const nextLimit = others.length ? Math.min(...others) : S.size;
    let g = "";
    S.settings.forEach((r) => { rows.push([r.group === g ? "" : r.group, r.label + (r.now ? " (now)" : ""), xx(r.size), B30_LIMIT_LC[r.binding] || r.binding]); g = r.group; });
    fillTable($("#bk-sens-set"), ["Setting", "Value", "Size", "What binds"], rows, 2);
    $("#bk-sens-setn").textContent = `One setting changes in each row and the rest stay as they are. Across every row the size runs from ${xx(S.settings_range[0])} to ${xx(S.settings_range[1])}. Alone, the loss budget would allow ${xx(S.sizes.es_budget)}, the volatility target ${xx(S.sizes.vol_target)} and the drawdown cap ${xx(S.sizes.drawdown_cap)}, so loosening the limit that binds gains at most ${fx(Math.max(0, nextLimit - S.size), 2)}x before the next one takes over.`;
  }

  function renderBookRisk() {
    const B = B30(), tiles = $("#bk-tiles");
    if (!tiles) return;
    if (!B) { tiles.replaceChildren(h("p", "empty", "The book engine is not in this build.")); return; }
    const t = B.tail, e95 = t.es95, e975 = t["es97.5"], S = B.sizes, L = B.limits, K = B.keep_names_hedge || {}, R = B.risk, X = B.exposure;
    const BCd = typeof DX19 !== "undefined" && DX19 && DX19.now ? bookCall(DX19.now) : null;
    const HI = BCd && BCd.menu ? BCd.menu.hi : (B.frontier || []).filter((r) => r.meets).pop() || null;      // v0.42.5: the logged full-size row
    const hiShort = HI && Math.abs(HI.gross - 1) < 1e-9 ? HI.short : K.short_nasdaq_frac;
    if (BUILD_CORE) rsKpi(tiles, [            // v0.49: the brief's four numbers
      [b30P(B.size, 0), "The share of the book the limits allow", `${BRIEF_LIMIT[B.binding]} decides${K.meets_all ? `; or hold all of it and short Nasdaq-100 futures worth ${b30P(hiShort, 0)} of NAV` : ""}`],
      [b30P(B.at_full.drawdown95, 0), "Loss in a bad year, fully invested", `a one-in-twenty year, peak to trough; the limit is ${b30P(L.max_drawdown, 0)}`],
      [b30P(R.vol, 0), "Volatility, fully invested", `the limit is ${b30P(L.vol_target, 0)}`],
      [fx(R.effective_bets, 1), "Independent bets, of nine", `${b30P(R.variance_share.market, 0)} of the risk is one thing: the Nasdaq-100`]]);
    else
    rsKpi(tiles, [
      [xx(B.size), "The size the limits allow", `${B30_LIMIT_LC[B.binding]} binds; ${K.meets_all ? `or keep every name and short ${b30P(HI && Math.abs(HI.gross - 1) < 1e-9 ? HI.short : K.short_nasdaq_frac, 0)} of NAV in Nasdaq-100 futures` : "no index hedge alone fits every limit"}`],
      [b30P(e95.governing, 1), "Average loss in the worst 5% of months, at 1.00x", `one-month 95% expected shortfall, a model estimate, most cautious of three methods; the budget is ${b30P(L.es_budget, 0)}`],
      [b30P(R.vol, 0), "Volatility at 1.00x", `factor model; the names' own covariance says ${b30P(R.vol_names_cov, 0)}; the target is ${b30P(L.vol_target, 0)}`],
      [fx(R.effective_bets, 1), "Independent bets, of nine", `${b30P(R.variance_share.market, 0)} of the variance is one factor, the Nasdaq-100`]]);
    const F = (B.findings || []).map((x) => x.replace(/(^|[\s(])-(\d)/g, "$1\u2212$2"));
    // v0.47: one wording for the short. The engine's sentence gives the exact minimum (81%); the ledger logs it in 5% steps (85%).
    if (F[1] && HI && Math.abs(HI.gross - 1) < 1e-9) F[1] = F[1].replace(/takes a Nasdaq-100 futures short of (\d+)% of NAV\.?$/, (m, p) => (Number(p) === Math.round(HI.short * 100) ? m : `takes a Nasdaq-100 futures short of at least ${p}% of NAV, the exact minimum, logged in 5% steps as ${b30P(HI.short, 0)}.`));
    if (BUILD_CORE) $("#bk-sub").textContent = `Nine AI stocks, measured on their own daily prices from ${isoNice(B.from)} to ${isoNice(B.asof)}. They move mostly as one bet on the Nasdaq-100, so the book is riskier than nine names suggests.`; else
    $("#bk-sub").textContent = `Every other desk sizes the S&P 500 or the Nasdaq-100. This one measures the book that is held: the nine names' own daily prices from ${isoNice(B.from)} to ${isoNice(B.asof)}, each name's betas to three outside factors (the Nasdaq-100, semiconductors net of the market, a 20-year Treasury bond), and the book's risk against its own limits.`;
    // the size
    if (BUILD_CORE) {            // v0.49: the brief: three limits, the size each allows, and the hedged alternative in four sentences
      $("#bk-size-p").textContent = "Each limit, taken alone, allows a different share of the book. The call is the smallest of them.";
      fillTable($("#bk-size"), ["Limit", "What it measures", "Limit", "Fully invested", "Share it allows"], [
        ["Loss in a bad year", "the fall from peak to trough in a one-in-twenty year", b30P(L.max_drawdown, 0), b30P(B.at_full.drawdown95, 0), b30P(S.drawdown_cap, 0) + (B.binding === "drawdown_cap" ? " (decides)" : "")],
        ["Volatility", "how far the book swings in a typical year", b30P(L.vol_target, 0), b30P(R.vol, 0), b30P(Math.min(S.vol_target, 1), 0) + (B.binding === "vol_target" ? " (decides)" : "")],
        ["Loss in a bad month", "the average of the worst 5% of months", b30P(L.es_budget, 0), b30P(e95.governing, 0), b30P(Math.min(S.es_budget, 1), 0) + (B.binding === "es_budget" ? " (decides)" : "")]], 2);
      $("#bk-keep-p").textContent = K.meets_all
        ? `The alternative is to keep every stock and hedge. Holding all nine at full size takes a Nasdaq-100 futures short worth ${b30P(hiShort, 0)} of NAV. That removes most of the market risk (beta falls to ${fx(HI && fin(HI.market_beta_left) ? HI.market_beta_left : K.market_beta_left, 2)}) and leaves a bet that these nine beat the index. Cutting to ${b30P(B.size, 0)} is simpler; the short keeps the stock picks. Both meet the same limits.`
        : `No index short alone brings the full-size book inside every limit, so the call is to cut to ${b30P(B.size, 0)}.`;
    } else {
      $("#bk-size-p").textContent = `${F[1] || ""} The decision engine supplies the baseline (it finds no evidence for any size but holding, so it holds 1.00x), and the tightest of the book's limits sets the size. Readings at 1.00x and at the size, on the same methods:`;
      const at = (x, k) => (k === "es_budget" ? e95.governing * x : k === "vol_target" ? R.vol * x : null);
      fillTable($("#bk-size"), ["Limit", "Measure", "At 1.00x", "Limit", "Size it allows", `At ${xx(B.size)}`, "Status at 1.00x"], [
        ["Expected-shortfall budget", "one month, mean of the worst 5%, most cautious of three methods", b30P(e95.governing), b30P(L.es_budget, 0), xx(S.es_budget), b30P(at(B.size, "es_budget")), S.es_budget < 1 ? "breached" : "within"],
        ["Volatility target", "annual, factor model at today's factor volatility", b30P(R.vol, 1), b30P(L.vol_target, 0), xx(S.vol_target), b30P(at(B.size, "vol_target")), S.vol_target < 1 ? "breached" : "within"],
        ["One-year drawdown cap", `95th percentile, constant-volatility simulation, drift ${b30P(L.drawdown_drift, 1)}`, b30P(B.at_full.drawdown95, 0), b30P(L.max_drawdown, 0), xx(S.drawdown_cap), "at the cap", S.drawdown_cap < 1 ? "breached" : "within"],
        ["Long exposure cap", "the nine names, long, as a share of NAV; a futures short beside them is not counted here", "1.00x", xx(L.max_gross), xx(S.gross_cap), xx(B.size), "within"]]
        .concat(fin(L.max_total_gross) ? [["Total gross limit", "long plus short, after every hedge is added", "1.00x", xx(L.max_total_gross), "", xx(B.size), "within"]] : []), 2);          // v0.48: the two gross rules, each by name
      $("#bk-keep-p").textContent = K.meets_all
        ? `Keeping every name at full size takes a Nasdaq-100 futures short of at least ${b30P(K.short_nasdaq_frac, 1)} of NAV ($${fx(K.notional_usd_per_100m / 1e6, 1)}m per $100m), the exact minimum; the call is logged in 5% steps${HI && Math.abs(HI.gross - 1) < 1e-9 ? `, ${b30P(HI.short, 0)} for this date${BCd && BCd.decision ? ` (decision ${BCd.decision.id})` : ""}` : ""}, and the logged figure is the one the call, the ledger and the record use; where a desk quotes the exact minimum it says so.${BCd && BCd.recomputed != null ? ` Held to every limit exactly, the engine now computes ${b30P(BCd.recomputed, 0)} for the same date; the logged call stands as written, and the next call is computed without the tolerance.` : ""} Total gross is then about ${fx(1 + (HI && Math.abs(HI.gross - 1) < 1e-9 ? HI.short : K.short_nasdaq_frac), 2)}x (1.00x long plus the short) and net about ${fx(1 - (HI && Math.abs(HI.gross - 1) < 1e-9 ? HI.short : K.short_nasdaq_frac), 2)}x. The ${xx(L.max_gross)} cap in the table is on the long exposure alone: it limits how far the names can be levered, not the long plus the short, which the three risk limits govern. At the exact minimum the short leaves a Nasdaq-100 beta of ${fx(K.market_beta_left, 2)}, ${b30P(K.vol, 0)} volatility, a ${b30P(K.es95, 1)} average loss in the worst 5% of months and a ${b30P(K.drawdown95, 0)} one-year drawdown; ${B30_LIMIT_LC[K.binding_after]} still binds. The choice between cutting gross and shorting the index is the PM's: the short keeps the stock-specific bets and the semis tilt, cutting gross keeps the market bet smaller and simpler. Both carry the same limits.`
        : (K.constraints && (K.constraints.failed || []).includes("gross_total"))
          ? `Keeping every name at full size would take a Nasdaq-100 futures short of about ${b30P(K.best_short, 0)} of NAV: ${fx(1 + K.best_short, 2)}x of long plus short, past the ${xx(L.max_total_gross)} limit on total gross. It is not on offer; the menu's high end is the largest row inside that limit.`
          : `No Nasdaq-100 short alone brings the full-size book inside every limit (the best, ${b30P(K.best_short, 0)} of NAV, leaves ${b30P(K.drawdown95, 0)} of one-year drawdown): cut gross to ${xx(B.size)}.`;
    }
    $("#bk-math").innerHTML = `<span class="mlabel">The method</span>daily total returns <var>r</var><sub>i,t</sub> = (<var>P</var><sub>t</sub> + <var>D</var><sub>t</sub>) / <var>P</var><sub>t&minus;1</sub> &minus; 1 (prices split-adjusted, dividends on their ex-dates); the book <var>r</var><sub>B,t</sub> = &Sigma; <var>w</var><sub>i</sub><var>r</var><sub>i,t</sub> at today's weights, a name without a price that day handing its weight to the others pro rata; factors: <var>m</var> = QQQ, <var>s</var> = SOXX &minus; &beta;<sub>t&minus;1</sub>QQQ (semis net of the market, the beta through the day before), <var>y</var> = a 20-year par bond repriced daily from the Treasury's par yields; betas by exponentially weighted least squares (half-life ${126} days; SPCX shrunk toward TSLA, weight <var>n</var>/(<var>n</var> + 126) on its own); &Sigma; = <var>B</var>&Phi;<var>B</var>&prime; + <var>D</var> with &Phi; the factors' 63-day exponentially weighted covariance; ES<sub>&alpha;</sub> one month by historical simulation of 21-day compounded returns, filtered historical simulation (standardized by RiskMetrics &lambda; 0.94 volatility, rescaled to today's) and a Student-t (&nu; 5) at the factor-model volatility; the governing ES is the largest of the three; sizes: ${b30P(L.es_budget, 0)} &divide; ES<sub>5%</sub>, ${b30P(L.vol_target, 0)} &divide; &sigma;, the largest leverage whose 95th-percentile one-year drawdown stays within ${b30P(L.max_drawdown, 0)}; the call is the smallest.`;
    // v0.32: the menu of size-and-hedge choices that meet every limit
    const FR = (B.frontier || []).filter((r) => r.meets);
    if (FR.length) {
      const lo = FR[0], hi = FR[FR.length - 1];
      if (BUILD_CORE) {          // v0.49: the brief's menu: seven columns, plain names
        $("#bk-front-p").textContent = "Hold more of the book and it takes a bigger index short to stay inside the limits. Every row carries about the same risk. What changes is the bet: at the top it is mostly the market, at the bottom it is mostly these nine stocks against the index.";
        fillTable($("#bk-front"), ["Share of the book held", "Nasdaq-100 short", "Volatility", "Loss in a bad year", "Market exposure left (beta)", "2022", "Cost of the short, a year"],
          FR.map((r) => [b30P(r.gross, 0), r.short ? pctPlain(r.short, 0) + " of NAV" : "none", pctPlain(r.vol, 0), pctPlain(r.drawdown95, 0), fx(r.market_beta_left, 2), b30S(r.y2022, 0), pctPlain(r.hedge_drag_ann, 1)]), 2);
      } else {
        $("#bk-front-p").textContent = `For each share of NAV held in the nine names, the smallest Nasdaq-100 futures short that brings the book inside every limit (the three risk limits, the ${xx(L.max_long != null ? L.max_long : L.max_gross)} cap on the long side${fin(L.max_total_gross) ? ` and the ${xx(L.max_total_gross)} limit on total gross` : ""}), with what that mix did on the names' own days since ${B.from.slice(0, 4)}. Every row shown with figures is at or inside each limit exactly (no tolerance; a row that is not says so), and they differ in what the book is a bet on. "Names" is the long exposure; total gross is the long plus the short. At the top the bet is mostly the market (beta ${fx(lo.market_beta_left, 2)} left); at the bottom it is mostly these nine names against the index (beta ${fx(hi.market_beta_left, 2)} left), and the short gives up the index's return to get there (${pctPlain(hi.hedge_drag_ann, 1)} a year since ${B.from.slice(0, 4)}, which the index may or may not keep paying).`;
        fillTable($("#bk-front"), ["Names (long), share of NAV", "Nasdaq-100 short", "Total gross", "Volatility", "Avg loss, worst 5% of months", "One-year drawdown, 95th pct", "Market beta left", "Average year since " + B.from.slice(0, 4), "2022", "Worst fall", "Cost of the short, a year"],
          (B.frontier || []).map((r) => r.meets ? [xx(r.gross), r.short ? pctPlain(r.short, 0) + " of NAV" : "none", xx(r.gross + (r.short || 0)), pctPlain(r.vol, 0), pctPlain(r.es95, 1), pctPlain(r.drawdown95, 0), fx(r.market_beta_left, 2), b30S(r.cagr, 0), b30S(r.y2022, 0), pctPlain(r.maxdd, 0), pctPlain(r.hedge_drag_ann, 1)]
            : [xx(r.gross), r.over_limit ? `over ${B30_FAILED(r)} at this step; recomputed on the next daily run` : "no short meets every limit", "", "", "", "", "", "", "", "", ""]), 2);
      }
      guard("How sure is the size", () => renderSensitivity(B), $("#bk-sens-tiles"));
      if (BUILD_CORE) $("#bk-front-read").textContent = `The 2022 column is what these nine stocks did, and they are in the book because they did well, so compare the rows rather than trusting the levels. The short is not free: it gives up the index's own return, ${pctPlain(hi.hedge_drag_ann, 1)} a year since ${B.from.slice(0, 4)}. Which row to hold is the manager's choice, not the rule's.`; else
      $("#bk-front-read").textContent = `How to read it: the history columns are what these nine names did, and they are in the book because they did well, so read the differences between rows rather than the levels. The rows run from ${pctPlain(lo.gross, 0)} of NAV with ${lo.short ? "a small short" : "no short"} to full size with a short of ${pctPlain(hi.short, 0)} at about the same volatility. If you believe these nine names will keep beating the index, the lower rows keep that bet and shed the market; if you do not, the upper rows are simpler and cheaper. That belief is the PM's, not the engine's.${lo.cash_in_record ? " The history columns include what the unused share of NAV earned in cash, so a row is comparable with the walk-forward call (the two-year Treasury yield stands in for a cash rate: it overstates cash when the curve is steep and understates it when the curve is inverted)." : ""}`;
    }
    // v0.32: the volatility-managed rule, tested on three records
    const VRl = B.vol_rule || {}, recs = [VRl.long_record, VRl.nasdaq_2017, VRl.book].filter(Boolean);
    if (recs.length) {
      const VN = { supported: "works", one_era: "one era only", chance: "no evidence", reversed: "reversed" };
      const bk = VRl.book && VRl.book.headline, lr = VRl.long_record && VRl.long_record.headline;
      $("#bk-rule-p").textContent = `Moreira and Muir (2017) found that scaling exposure by target variance over last month's realized variance raised Sharpe ratios on the market and most factors. The engine tried it the way it tries every rule: the monthly utility gain over holding for a risk-averse investor (the decision engine's risk aversion), its t by the equal-weighted cosine test, against the best of ${VRl.n_rules} variants tried (so the bar is ${fx(VRl.t_bar, 2)}, the expected best of that many useless rules), and both halves of each record. ${lr ? `On the Nasdaq-100 future since 1999 the rule lifted the Sharpe from ${fx(lr.sharpe_hold, 2)} to ${fx(lr.sharpe_rule, 2)}, cut the worst fall from ${pctPlain(lr.maxdd_hold, 0)} to ${pctPlain(lr.maxdd_rule, 0)}, and its utility t of ${fx(lr.t, 2)} clears the ${fx(VRl.t_bar, 2)} bar${lr.t_at_5x_cost != null ? ` (${fx(lr.t_at_5x_cost, 2)} at five times the cost)` : ""}, with a gain in each third of the record: ${VN[VRl.long_record.verdict] || VRl.long_record.verdict}. The gain lives in the two long crashes, though: from 2003 on the t is ${lr.from_2003 ? fx(lr.from_2003.t, 2) : "n/a"}, so the rule helps in a 2000 or a 2008 and is about neutral otherwise. ` : ""}${bk ? `On the book's own days since 2017 it cost utility (t ${fx(bk.t, 2)}; Sharpe ${fx(bk.sharpe_rule, 2)} against ${fx(bk.sharpe_hold, 2)} holding), because the names' crashes were short and the recoveries fast. ` : ""}${bk && fin(bk.exposure_now) ? `Today it reads ${xx(bk.exposure_now)} for the book, ${bk.exposure_now < B.size - 0.005 ? `below the call's ${xx(B.size)}: adopted, it would cut the size, and it is not adopted` : bk.exposure_now > B.size + 0.005 ? `above the call's ${xx(B.size)}, so it would not change the call` : "the same as the call"}. ` : ""}It is adopted as a reading beside the limits, not as the size: the record that supports it is one index over two crashes, and the book's own record does not.`;
      fillTable($("#bk-rule"), ["Record", "Months", "Utility gain t", "Bar (best of " + VRl.n_rules + ")", "Sharpe, rule", "Sharpe, holding", "Worst fall, rule", "Worst fall, holding", "First half t", "Second half t", "Average exposure", "Verdict"],
        recs.map((r) => { const t = r.headline; return [r.name.charAt(0).toUpperCase() + r.name.slice(1), String(t.months), fx(t.t, 2), fx(r.t_bar, 2), fx(t.sharpe_rule, 2), fx(t.sharpe_hold, 2), pctPlain(t.maxdd_rule, 0), pctPlain(t.maxdd_hold, 0), fx(t.halves.first.t, 2), fx(t.halves.second.t, 2), xx(t.avg_exposure), h("span", "rs-v rs-v-" + (r.verdict === "supported" ? "supported" : r.verdict === "one_era" ? "one-era" : "no-evidence"), VN[r.verdict] || r.verdict)]; }), 1);
      const rl = VRl.rule || {};
      $("#bk-rule-math").innerHTML = `<span class="mlabel">The rule and the test</span><var>x</var><sub>t</sub> = min(cap, &sigma;<sub>target</sub><sup>2</sup> / &sigma;&#770;<sub>t&minus;1</sub><sup>2</sup>), with &sigma;&#770; the realized volatility of the previous ${rl.window} trading days, set at each month's last close and held through the next month (target ${pctPlain(rl.target, 0)}, cap ${xx(rl.cap)}); the rest in cash, borrowing at cash above 1x, ${fx(2, 0)} bp a side on each change; the test statistic is the mean of <var>u</var>(1 + <var>r</var><sub>rule</sub>) &minus; <var>u</var>(1 + <var>r</var><sub>hold</sub>) over months, <var>u</var> the CRRA utility with &gamma; = ${fx(VRl.gamma, 1)}, its <var>t</var> by the equal-weighted cosine test; variants tried: windows of 21, 63 and 126 days, targets of 15% and 20%, caps of 1.0x and 1.5x, and the inverse-volatility form; the bar is the expected maximum of ${VRl.n_rules} independent null <var>t</var> statistics.`;
    }
    // exposures
    const rc = Object.fromEntries((R.contributions || []).map((c) => [c.name, c]));
    $("#bk-exp-p").textContent = `${F[2] || ""} ${X.semis < -0.1 ? "The semis column is the surprise: net of the market the book is short semiconductors, because the buyers of AI capacity (Microsoft, Amazon, Alphabet, Meta) lag on days the sellers (Nvidia, Broadcom) beat the market. " : ""}Rates betas are on the 20-year bond's return, so a negative beta means the name falls when bonds rally.`;
    fillTable($("#bk-exp"), ["Name", "Weight", "Nasdaq-100 beta", "Semis net of market", "20-year bond", "Stock-specific volatility", "Share of risk", "Days of history"],
      (B.betas || []).map((b) => [b.name + (b.prior ? ` (leans on ${b.prior})` : ""), b30P(B.weights[b.name], 0), fx(b.market, 2), fx(b.semis, 2), fx(b.rates, 2), b30P(b.specific_vol, 0), b30P(rc[b.name] && rc[b.name].share, 0), String(b.days)])
        .concat([["The book", "100%", fx(X.market, 2), fx(X.semis, 2), fx(X.rates, 2), "", "100%", ""]]), 1);
    // tail
    const VB = B.var_backtest || {};
    $("#bk-tail-p").textContent = `One-month expected shortfall, three ways, at 95% (the budget's definition) and 97.5% (the Basel standard). The record holds ${B.days.toLocaleString()} days; overlapping 21-day windows give ${t.months.toLocaleString()} months. ${F[5] || ""} A normal model at today's volatility understates this book's daily tail; history's own shapes do not, which is why the size uses the most cautious method.`;
    fillTable($("#bk-tail"), ["Measure", "Historical", "Filtered historical", "Student-t", "Governing"], [
      ["One month, 95% ES", b30P(e95.historical), b30P(e95.filtered), b30P(e95.student_t), b30P(e95.governing)],
      ["One month, 97.5% ES", b30P(e975.historical), b30P(e975.filtered), b30P(e975.student_t), b30P(e975.governing)],
      ["One day, 99% VaR", b30P(t.day.var99_hist, 2), "", "", `${b30P(t.day.var99_now, 2)} at today's volatility (normal)`],
      ["One day, 99% ES", b30P(t.day.es99_hist, 2), "", "", ""]], 1);
    fillTable($("#bk-var"), ["VaR model, one day 99%", "Days", "Breaches", "Expected", "Proportion test p", "Average loss when breached", "Average VaR on those days"],
      ["normal", "filtered"].filter((k) => VB[k] && VB[k].days).map((k) => [VB[k].model, VB[k].days.toLocaleString(), String(VB[k].breaches), fx(VB[k].expected, 0), VB[k].p < 0.001 ? "under 0.001" : fx(VB[k].p, 3), b30P(VB[k].avg_loss_given_breach, 2), b30P(VB[k].avg_var_on_breach, 2)]), 1);
    // hedges
    const H = B.hedges || {}, P = H.policies || {};
    $("#bk-hedge-p").textContent = `${F[3] || ""} Every ratio is known at the close before the day it is used, and every hedge leg is measured as a future (its return less cash), ${isoNice(H.from)} to ${isoNice(H.to)}. The index short buys its protection with the index's return: it gave up ${b30P(-(P.nasdaq_beta || {}).leg_mean_ann, 0)} a year in a decade when the Nasdaq-100 compounded, which is the price of the insurance, not a flaw in it. The bond did not hedge this book in either form.`;
    fillTable($("#bk-hedge"), ["Policy", "Volatility", "Variance cut", "Average year", "Worst 5% of days", "Worst 10% of months", "One-month 95% ES", "Worst drawdown", "2022", "Sharpe"],
      Object.keys(B30_POLICY).filter((k) => P[k]).map((k) => { const p = P[k]; return [B30_POLICY[k], b30P(p.vol, 0), k === "none" ? "" : b30P(p.variance_cut, 0), b30S(p.mean_ann, 0), b30S(p.worst_5pct_days, 2), b30S(p.worst_10pct_months, 1), b30P(p.es95_month, 1), b30P(p.max_drawdown, 0), b30S(p.y2022, 0), fx(p.sharpe, 2)]; }), 1);
    // stress
    $("#bk-ep-p").textContent = "The engine's episodes replayed on the names' own returns (SPCX had not listed; its weight goes to the others). The worst point is the deepest the book fell inside the window.";
    fillTable($("#bk-ep"), ["Episode", "Window", "Book", "Worst point", "Nasdaq-100", "Semis (SOXX)", "20-year bond", "Worst name"],
      (B.episodes || []).map((x) => [x.episode, `${isoNice(x.from)} to ${isoNice(x.to)}`, b30S(x.book, 1), b30S(x.worst_point, 1), b30S(x.nasdaq, 1), b30S(x.semis_etf, 1), b30S(x.bond20, 1), `${x.worst_name} ${b30S(x.worst_name_return, 0)}`]), 2);
    // v0.47: the mapping of each scenario onto the book is the engine's own sentence (scenarios_method) when the daily
    // file carries it: the AI leg loads on the book's own return in excess of the Nasdaq-100. A file from before
    // that change routed the AI leg through the semis factor, and says so.
    const scMethod = typeof B.scenarios_method === "string" && B.scenarios_method.trim() ? B.scenarios_method.trim().replace(/\.?$/, ".")
      : "The engine's scenarios through the measured betas (assumptions, not forecasts; in this file the scenarios' AI move beyond the Nasdaq-100 is carried by the semis factor).";
    const scNew = (B.scenarios || []).some((x) => x && x.ai_vs_nasdaq != null);
    $("#bk-sc-p").textContent = `${scMethod} The bond is the 20-year par bond repriced for the yield move. The last column holds the names and shorts ${b30P(K.best_short, 0)} of NAV in Nasdaq-100 futures, the exact minimum${HI && Math.abs(HI.gross - 1) < 1e-9 && Math.round(HI.short * 100) !== Math.round(K.best_short * 100) ? ` (the call logs ${b30P(HI.short, 0)})` : ""}.`;
    fillTable($("#bk-sc"), ["Scenario", "Nasdaq-100", scNew ? "AI names beyond the Nasdaq-100" : "Semis net", "Long yield", "Book", "Book plus 30% bond", "Book plus index short", "Worst name"],
      (B.scenarios || []).map((x) => [x.scenario, b30S(x.nasdaq, 0), b30S(x.ai_vs_nasdaq != null ? x.ai_vs_nasdaq : x.semis_vs_nasdaq, 0), bp(x.dy_bp), b30S(x.book, 1), b30S(x.with_bond_30, 1), b30S(x.with_nasdaq_hedge, 1), `${x.worst_name} ${b30S(x.worst_name_move, 0)}`]), 1);
    fillTable($("#bk-wd"), ["Worst days", "Book", "Nasdaq-100", "Semis (SOXX)", "20-year bond"],
      (B.worst_days || []).map((x) => [isoNice(x.date), b30S(x.book, 1), b30S(x.nasdaq, 1), b30S(x.semis_etf, 1), b30S(x.bond20, 1)]), 1);
    // correlation
    const C = B.correlation || {};
    $("#bk-corr-p").textContent = `One definition: ${C.definition}, with the engine's hysteresis (enter a state at 0.10, leave it at 0). Today ${sgn2(C.book_63d)}, ${C.state}${C.state_since ? ` since ${isoNice(C.state_since)}` : ""}; the Nasdaq-100 on the same definition ${sgn2(C.nasdaq_63d)}; the book's 36-month correlation of monthly returns ${sgn2(C.book_36m_monthly)}. Other desks quote other definitions (Today's call quotes the daily market file's Nasdaq-100 against the long Treasury on a 63-day half-life, the Hedge test the S&P 500 against the 10-year by month, the Futures desk the S&P 500 future against Treasury futures); they are labeled where they appear and are not interchangeable.`;
    fillTable($("#bk-corr"), ["On the book's worst 5% of days", "Days", "Book, average", "Bond, average", "Bond up on", "Bond offset per dollar"],
      (C.shock || []).map((g) => [g.group, String(g.days), b30S(g.avg_equity, 1), b30S(g.avg_bond, 2), b30P(g.bond_up_share, 0), b30P(g.offset, 0)]), 1);
    // growth chart
    const D = B.drawdowns || {}, M = D.monthly || {};
    if (Array.isArray(M.months) && M.months.length > 2) {
      const yr = (s) => +s.slice(0, 4) + (+s.slice(5, 7) - 1) / 12;
      xyChart($("#bk-chart"), { height: 250, label: "Growth of one dollar, the book at today's weights against the Nasdaq-100, log scale", padL: 52,
        series: [{ pts: M.months.map((m, i) => [yr(m), Math.log(M.book[i])]), color: "var(--s1)", name: "The book" },
                 { pts: M.months.map((m, i) => [yr(m), Math.log(M.nasdaq[i])]), color: "var(--s2)", name: "Nasdaq-100 (QQQ)" }],
        xticks: [2017, 2019, 2021, 2023, 2025].map((y) => [y, String(y)]), yfmt: (v) => "$" + fx(Math.exp(v), Math.exp(v) < 10 ? 1 : 0) });
      legendLines($("#bk-chart-leg"), [["var(--s1)", `The book: ${b30P(D.cagr, 0)} a year, worst drawdown ${b30P(D.max, 0)} (${isoNice(D.peak)} to ${isoNice(D.trough)}), ${b30P(D.now, 0)} below its peak now`],
        ["var(--s2)", `Nasdaq-100: ${b30P(D.nasdaq_cagr, 0)} a year, worst drawdown ${b30P(D.nasdaq_max, 0)}`]]);
    }
    // liquidity
    const LQ = B.liquidity || [];
    $("#bk-liq-p").textContent = `Days to sell each position at ${b30P(0.2, 0)} of its 20-day average dollar volume. At $100m of NAV nothing takes as long as a day; the column at $1bn shows where size starts to matter.`;
    fillTable($("#bk-liq"), ["Name", "Average daily volume", "Position at $100m", "Days at $100m", "Days at $1bn"],
      LQ.map((x) => [x.name, `$${fx(x.adv_usd / 1e9, 1)}bn`, `$${fx(x.position_usd / 1e6, 0)}m`, fx(x.days_100m, 3), fx(x.days_1bn, 2)]), 1);
    // validation and limits
    // v0.47: the planted-beta self-test is carried from the build's snapshot (selftest); a daily file's own "validation" block is about prices and is shown on the Data lineage desk
    const V = B.selftest || (B.validation && B.validation.mean_abs_beta_error != null ? B.validation : {});
    // v0.47: what the run itself flagged (book.json warnings), and how far the Treasury file lags the prices
    const warn = Array.isArray(B.warnings) ? B.warnings.filter((w) => typeof w === "string" && w) : [];
    const lagT = fin(B.treasury_lag_bdays) && B.treasury_lag_bdays > 0 ? `The Treasury yields in this run are ${B.treasury_lag_bdays} business day${B.treasury_lag_bdays === 1 ? "" : "s"} older than the prices${B.limits && isoOk(B.limits.cash_rate_date) ? ` (cash rate as of ${isoNice(B.limits.cash_rate_date)})` : ""}. ` : "";
    const wn = $("#bk-warn");
    if (wn) { wn.hidden = !(warn.length || lagT); wn.textContent = `${warn.length ? `This run's warnings: ${warn.join(" ")} ` : ""}${lagT}`.trim(); }
    $("#bk-val-p").textContent = V.mean_abs_beta_error != null ? `On a synthetic world with planted betas (nine names, a fat-tailed market, a semis factor, a bond from simulated yields, the last name listing ninety days before the end), the engine recovered the betas with a mean error of ${fx(V.mean_abs_beta_error, 2)} (largest ${fx(V.max_abs_beta_error, 2)}) and the book's Nasdaq-100 exposure as ${fx(V.book_exposure.market, 2)} against ${fx(V.planted_exposure.market, 2)} planted; the short-history name leans on the others' average as designed.` : "";
    const ul = $("#bk-limits"); ul.replaceChildren(); (B.limitations || []).forEach((l) => ul.append(h("li", null, l)));
  }

  /* v0.30: THE RESEARCH INVENTORY. Every edge or rule the engine has tested, one row each, joined from the desks' own
     shipped results (scripts/snapshot_v30.py inventory()); nothing is re-run here. */
  const invMinus = (x) => String(x || "").replace(/(^|[\s(;])-(\d)/g, "$1\u2212$2").replace(/\u22120\.00\b/g, "0.00").replace(/\u22120\.0%/g, "0.0%");
  const INV_ORDER = ["works", "promising", "faded", "in sample only", "failed", "untested"];
  const INV_CLASS = { works: "supported", promising: "one-era", faded: "one-era", "in sample only": "one-era", failed: "no-evidence", untested: "no-evidence" };
  function renderInventory() {
    const I = (typeof SNAP30 !== "undefined" && SNAP30 && SNAP30.inventory) || null, tiles = $("#inv-tiles");
    if (!tiles) return;
    if (!I || !Array.isArray(I.rows)) { tiles.replaceChildren(h("p", "empty", "The inventory is not in this build.")); return; }
    const c = I.counts || {}, n = I.rows.length;
    rsKpi(tiles, [[String(n), "Edges and rules tested", `across ${new Set(I.rows.map((r) => r.desk)).size} desks`],
      [String(c.works || 0), "Work", "passed every test their desk sets, out of sample"],
      [String((c.faded || 0) + (c.promising || 0) + (c["in sample only"] || 0)), "Faded, promising or in sample only", "real once, not yet proven, or never tested out of sample"],
      [String(c.failed || 0), "Failed", `${c.untested || 0} more wait for data`]]);
    $("#inv-p").textContent = `What survives an honest test is short. ${(I.notes || []).map((x) => x.replace(/^[a-z ]+: /, (m) => m.charAt(0).toUpperCase() + m.slice(1))).join(". ")}. Each row links to the desk that ran it; the verdict is that desk's own, in one vocabulary.`;
    const sel = $("#inv-filter");
    if (sel && !sel.options.length) {
      [["all", "Every verdict"]].concat(INV_ORDER.map((v) => [v, v.charAt(0).toUpperCase() + v.slice(1)])).forEach(([v, t]) => { const o = document.createElement("option"); o.value = v; o.textContent = t; sel.append(o); });
      sel.addEventListener("change", () => renderInventory());
    }
    const want = sel ? sel.value : "all";
    const rows = I.rows.filter((r) => want === "all" || r.verdict === want).slice().sort((a, b) => INV_ORDER.indexOf(a.verdict) - INV_ORDER.indexOf(b.verdict) || a.desk.localeCompare(b.desk));
    const t = $("#inv-table");
    fillTable(t, ["Verdict", "Desk", "Family", "What was tested", "How", "Result", "p", "Record to"], rows.map((r) => {
      const a = h("a", null, r.desk); a.href = r.href;
      return [h("span", "rs-v rs-v-" + (INV_CLASS[r.verdict] || "no-evidence"), r.verdict), a, r.family, r.test, r.method, invMinus(r.stat), fin(r.p) ? (r.p < 0.001 ? "under 0.001" : fx(r.p, 3)) : "", String(r.through || "")];
    }), 6);
    const ul = $("#inv-key"); if (ul) { ul.replaceChildren(); INV_ORDER.forEach((v) => ul.append(h("li", null, `${v}: ${(I.verdicts || {})[v] || ""}`))); }
  }

  /* v0.31: THE LIBRARY. v0.45: every desk outside the four groups, on the seven shelves boot.js defines (SHELVES);
     the index and the menu read the same list, so a desk cannot be on a shelf and missing from the index. */
  function renderLibrary() {
    const box = $("#lib-grid");
    if (!box || box.childElementCount) return;
    const jump = $("#lib-jump");
    SHELVES.forEach(([key, name, sub, views]) => {
      const here = views.filter((v) => document.getElementById("view-" + v));
      if (!here.length) return;
      const sec = h("section", "lib-sec");
      sec.id = "shelf-" + key;
      sec.append(h("h2", null, name), h("p", "lib-sub", sub));
      const ul = h("ul", "lib-list");
      here.forEach((v) => {
        const li = h("li"), a = h("a", null, TAB_NAME[v] || v);
        a.href = "#" + v;
        li.append(a, h("span", null, (typeof DESK_GUIDE === "object" && DESK_GUIDE[v] && DESK_GUIDE[v].q) || ""));
        ul.append(li);
      });
      sec.append(ul);
      box.append(sec);
      if (jump) { const j = h("a", null, `${name} `); j.append(h("span", "lib-n", String(here.length))); j.href = "#shelf-" + key; jump.append(j); }
    });
  }

  /* v0.50: WHAT IS IN THE BOOK. The brief named the nine stocks and never showed their weights. One table: the
     weight of each, its share of the book's risk, and how much it moves with the Nasdaq-100. Drawn on the brief. */
  const BRIEF_COMPANY = { MSFT: "Microsoft", AMZN: "Amazon", GOOGL: "Alphabet", NVDA: "Nvidia", META: "Meta", TSLA: "Tesla", AVGO: "Broadcom", ORCL: "Oracle", SPCX: "SpaceX" };
  function renderBriefHoldings() {
    const view = $("#view-book"), B = B30();
    if (!view || !B || !B.risk || !Array.isArray(B.risk.contributions)) return;
    let sec = $("#bk-hold-s");
    if (!sec) {
      sec = h("section", "section");
      sec.id = "bk-hold-s";
      sec.setAttribute("aria-labelledby", "bk-hold-t");
      const head = h("div", "section-head"), h2 = h("h2", null, "Nine stocks, their weights and their share of the risk");
      h2.id = "bk-hold-t";
      head.append(h("p", "eyebrow", "The holdings"), h2);
      const pr = h("p", "prose"); pr.id = "bk-hold-p";
      const tw = h("div", "tablewrap"), tb = h("table", "data"); tb.id = "bk-hold";
      tw.append(tb);
      sec.append(head, pr, tw);
      const first = view.querySelector(":scope > section.section");
      if (first) first.before(sec); else view.append(sec);
    }
    const beta = Object.fromEntries((B.betas || []).map((b) => [b.name, b.market]));
    const rows = B.risk.contributions.slice().sort((a, b) => b.weight - a.weight || b.share - a.share);
    const top = rows.slice().sort((a, b) => b.share - a.share)[0];
    const co = (n) => BRIEF_COMPANY[n] || n;
    $("#bk-hold-p").textContent = `The weights are set by the model book and do not change with the call: the call scales all nine together. Risk is less even than the weights. ${co(top.name)} is ${b30P(top.weight, 0)} of the money and ${b30P(top.share, 0)} of the risk.`;
    fillTable($("#bk-hold"), ["Stock", "Ticker", "Weight", "Share of the book's risk", "Beta to the Nasdaq-100"],
      rows.map((r) => [co(r.name), r.name, b30P(r.weight, 0), b30P(r.share, 0), fin(beta[r.name]) ? fx(beta[r.name], 2) : "n/a"]), 2);
  }

  /* v0.56: THE HEDGE ORDER. Three hedges in the order the book relies on them, each with what its test says:
       1. the Nasdaq-100 short, the hedge in the call (book.json hedges, measured on the book's own days);
       2. crash cover on a fixed premium budget (track.json cover; option prices modelled, so not in the sized call);
       3. Treasuries, a tested method that left the call (its reading is still logged with every entry).
     Drawn after the menu on both sites. Every figure is read from the day's files; a file without the block says so. */
  function renderHedgeOrder() {
    const view = $("#view-book"), B = B30();
    if (!view || !B) return;
    let sec = $("#bk-order-s");
    if (!sec) {
      const anchor = view.querySelector('section.section[aria-labelledby="bk-front-t"]');
      if (!anchor) return;
      sec = h("section", "section");
      sec.id = "bk-order-s";
      sec.setAttribute("aria-labelledby", "bk-order-t");
      const head = h("div", "section-head"), h2 = h("h2", null, "Three hedges, in the order the book relies on them");
      h2.id = "bk-order-t";
      const pr = h("p", "prose"); pr.id = "bk-order-p";
      head.append(h("p", "eyebrow", "Hedges"), h2, pr);
      const ol = h("ol", "hedge-order"); ol.id = "bk-order";
      const sub = h("h3", "hedge-sub", "What the crash-cover budget bought"); sub.id = "bk-cover-h";
      const cp = h("p", "prose"); cp.id = "bk-cover-p";
      const t1 = h("div", "tablewrap"), a = h("table", "data"); a.id = "bk-cover-ep";
      const t2 = h("div", "tablewrap"), b = h("table", "data"); b.id = "bk-cover-book";
      t1.append(a); t2.append(b);
      const rd = h("p", "prose"); rd.id = "bk-cover-read";
      const nt = h("p", "hint"); nt.id = "bk-cover-note";
      const th = h("h3", "hedge-sub", "The same idea in traded prices"); th.id = "bk-traded-h";
      const tp = h("p", "prose"); tp.id = "bk-traded-p";
      const t3 = h("div", "tablewrap"), c = h("table", "data"); c.id = "bk-traded";
      t3.append(c);
      const tr = h("p", "prose"); tr.id = "bk-traded-read";
      const tn = h("p", "hint"); tn.id = "bk-traded-note";
      sec.append(head, ol, sub, cp, t1, rd, t2, nt, th, tp, t3, tr, tn);
      anchor.after(sec);
    }
    const P = (B.hedges || {}).policies || {}, none = P.none || {}, nq = P.nasdaq_beta || {}, bd = P.bond_when_it_hedges || {};
    const T = typeof SNAP38 !== "undefined" && SNAP38 ? SNAP38 : null, CVraw = T && T.cover, okS = (x) => !!x && typeof x === "object" && !!x.sleeve && Array.isArray(x.sleeve.episodes) && Array.isArray(x.sleeve.years),
      CV = CVraw && typeof CVraw === "object" && okS(CVraw.vix_call) && okS(CVraw.put) && fin(CVraw.budget) ? CVraw : null;
    const dec = typeof decisionFor === "function" ? decisionFor(B.asof) : null, lc = dec && dec.call ? dec.call : null;
    const FR = (B.frontier || []).filter((r) => r.meets);
    const hi = lc && lc.menu_high ? lc.menu_high : FR.length ? FR[FR.length - 1] : null;
    const p0 = (v) => b30P(v, 0), nav = (v) => (fin(v) ? `${pct(v, 1)} of NAV` : "n/a");
    $("#bk-order-p").textContent = "The call sizes the book and offers one hedge with it. Two more are tested beside it and are not in the call. Each row says what the test found and what the hedge costs.";
    const item = (n, name, role, text, cls) => { const li = h("li", cls || null), hd = h("div"); hd.append(h("h3", null, `${n}. ${name}`), h("p", "role", role)); li.append(hd, h("p", null, text)); return li; };
    const one = fin(nq.vol) && fin(none.vol)
      ? `The call's second row: hold all nine stocks and short the index${hi && fin(hi.short) && hi.short > 0 ? `, today worth ${p0(hi.short)} of NAV` : ""}. On the book's own days a short at the book's beta cut its volatility from ${p0(none.vol)} to ${p0(nq.vol)} and held the worst loss to ${p0(nq.max_drawdown)} (${p0(none.max_drawdown)} unhedged). In 2022 the hedged book returned ${b30S(nq.y2022, 0)} against ${b30S(none.y2022, 0)}. It gave up the index's return, ${p0(-nq.leg_mean_ann)} a year over this record, and it leaves the part of a loss that is specific to these nine stocks.`
      : "The call's second row: hold all nine stocks and short the index. The test of it is not in this file.";
    const cs = CV && CV.vix_call.sleeve, ps = CV && CV.put.sleeve;
    // v0.57: Cboe's two cover indices against the S&P 500, priced from traded options (cover.traded). Used only whole.
    const okT = (x) => !!x && typeof x === "object" && Array.isArray(x.episodes) && Array.isArray(x.years) && fin(x.median_year) && typeof x.index === "string" && !!x.maxdd && fin(x.maxdd.index) && fin(x.maxdd.base);
    const TR = CV && CV.traded && typeof CV.traded === "object" && okT(CV.traded.vix_call) && okT(CV.traded.put) ? CV.traded : null;
    const ep = (s, k) => { const e = s && (s.episodes || []).find((x) => x && typeof x.name === "string" && x.name.startsWith(k)); return e ? e.sleeve : null; };
    const two = CV
      ? `A fixed ${b30P(CV.budget, 0)} of NAV a year spent on options held two to four months from expiry: calls on the VIX, or puts on the Nasdaq-100. In the model a typical year costs ${b30P(-cs.median_year, 1)} of NAV. In the 2020 crash the calls were worth ${nav(ep(cs, "2020"))} at the low and the puts ${nav(ep(ps, "2020"))}; in 2022 they returned ${nav(ep(cs, "2022"))} and ${nav(ep(ps, "2022"))}. It covers a fast crash and little else. ${TR ? "Its own option prices are modelled, so it stays out of the sized call; Cboe's traded indices, below, test the same idea in its one-month form." : "The option prices are modelled, so it stays out of the sized call until it is tested on traded prices."}`
      : "A fixed share of NAV a year spent on options that pay many times their cost in a fast fall: calls on the VIX, or puts on the Nasdaq-100. The test of it is written by the daily run and is not in this copy of the page.";
    const state = lc && typeof lc.bond_state === "string" ? lc.bond_state.replace(/_/g, " ") : null;
    const three = fin(bd.vol) && fin(none.vol)
      ? `Long 20-year Treasuries, held only when their correlation with the book says they hedge, barely moved its volatility (${b30P(bd.vol, 1)} against ${b30P(none.vol, 1)}). The worst loss was ${p0(bd.max_drawdown)} against ${p0(none.max_drawdown)} unhedged, and 2022 was ${b30S(bd.y2022, 0)} against ${b30S(none.y2022, 0)}. The bond leg was named in each call but never counted in the record. The reading is still logged every day${lc ? ` (today: ${lc.bond_hedge === "on" ? "on" : "off"}${state ? `, the stock-bond state is ${state}` : ""})` : ""}, and it returns to the call if it starts removing risk on the book's own days.`
      : "Long 20-year Treasuries, held only when their correlation with the book says they hedge. The test of it is not in this file.";
    $("#bk-order").replaceChildren(item(1, "Nasdaq-100 short", "In the call", one, "in-call"), item(2, "Crash cover", "Insurance, not in the call", two), item(3, "Treasuries", "Tested, left the call", three));
    ["#bk-cover-h", "#bk-cover-p", "#bk-cover-read", "#bk-cover-note"].forEach((q) => { $(q).hidden = !CV; });
    ["#bk-traded-h", "#bk-traded-p", "#bk-traded-read", "#bk-traded-note"].forEach((q) => { $(q).hidden = !TR; });
    $("#bk-traded").parentElement.hidden = !TR;
    $("#bk-cover-ep").parentElement.hidden = !CV;
    $("#bk-cover-book").parentElement.hidden = true;
    if (!CV) return;
    const names = [];
    const eps = (s) => (s.episodes || []).filter((e) => e && typeof e.name === "string" && typeof e.from === "string");
    [cs, ps].forEach((s) => eps(s).forEach((e) => { if (!names.includes(e.name)) names.push(e.name); }));
    const order = eps(cs).concat(eps(ps)).reduce((m, e) => (m[e.name] = m[e.name] || e, m), {});
    names.sort((a, b) => (order[a].from < order[b].from ? -1 : 1));
    const get = (s, n) => (s.episodes || []).find((e) => e && e.name === n);
    $("#bk-cover-p").textContent = `Per ${b30P(CV.budget, 0)} of NAV a year, in the named falls. Each purchase is a twelfth of the budget, bought about four months from expiry and sold at about two. The VIX futures are real and end on ${isoNice(cs.to)}; the Nasdaq-100 and the VIX run to ${isoNice(ps.to)}. A dash means the record does not cover that fall.`;
    fillTable($("#bk-cover-ep"), ["Fall", "Dates", "Nasdaq-100", "VIX, start to high", "VIX calls, share of NAV", "Nasdaq-100 puts, share of NAV"],
      names.map((n) => { const c = get(cs, n), p = get(ps, n), e = c || p; return [n, `${isoNice(e.from)} to ${isoNice(e.to)}`, fin(e.index) ? b30S(e.index, 0) : (p && fin(p.index) ? b30S(p.index, 0) : "n/a"), fin(e.vix_start) ? `${fx(e.vix_start, 0)} to ${fx(e.vix_high, 0)}` : "n/a", c ? pct(c.sleeve, 1) : "n/a", p ? pct(p.sleeve, 1) : "n/a"]; }), 2);
    const yr = (s, y) => { const r = (s.years || []).find((x) => Array.isArray(x) && x[0] === y); return r ? r[1] : null; };
    const sens = (rows) => { const v = (rows || []).map((r) => r.covid).filter(fin); return v.length ? `${pct(Math.min(...v), 1)} to ${pct(Math.max(...v), 1)}` : null; };
    const sc = sens(CV.vix_call.sensitivity), sp = sens(CV.put.sensitivity), kept = yr(cs, 2020);
    $("#bk-cover-read").textContent = `Read it as insurance. ${p0(cs.lost_most)} of the call purchases and ${p0(ps.lost_most)} of the put purchases lost most of their premium, and the calls paid in ${cs.years_paid} of ${cs.years_counted} full years. The 2020 figure depends on the assumed option prices (${sc ? `calls ${sc}` : ""}${sc && sp ? ", " : ""}${sp ? `puts ${sp}` : ""} of NAV across the three assumptions)${fin(kept) ? `, and on taking the gain: sold on schedule instead of at the low, the calls kept ${pct(kept, 1)} of NAV for 2020` : ""}. A slow fall like 2022 is the index short's job, not this sleeve's.`;
    const N = CV.now, pr = N && Array.isArray(N.put) ? N.put : [], mid = pr[Math.floor(pr.length / 2)], cov = pr.map((r) => r.notional_covered).filter(fin);
    const rows = [];
    [["VIX calls", CV.vix_call.book], ["Nasdaq-100 puts", CV.put.book]].forEach(([nm, bk]) => {
      const R = ((bk && bk.rows) || []).filter((r) => r.record === "rule");
      R.forEach((r) => rows.push([r.budget ? `${nm}, ${b30P(r.budget, r.budget < 0.01 ? 1 : 0)} a year` : `No cover (${isoNice(bk.from)} to ${isoNice(bk.to)})`, b30S(r.cagr, 1), b30P(r.maxdd, 1), b30S(r.y2020, 1), b30S(r.y2022, 1)]));
    });
    $("#bk-cover-book").parentElement.hidden = !rows.length;
    if (rows.length) fillTable($("#bk-cover-book"), ["The rule's record, with the sleeve added", "Return a year", "Worst loss", "Feb 19 to Mar 23, 2020", "2022"], rows, 1);
    $("#bk-cover-note").textContent = `${rows.length ? "" : "The sleeve's effect on the rule's own record is computed by the daily run and is not in this file yet. "}${N && mid ? `Today the budget is $${Math.round(N.monthly_per_million).toLocaleString("en-US")} a month for each $1m of NAV. With the VIX at ${fx(N.vix, 1)} on ${isoNice(N.date)}, higher than on ${p0(N.vix_pct_since_1990)} of days since 1990, the model prices the put at ${b30P(mid.premium, 1)} of the amount covered, so two open purchases would cover about ${p0(mid.notional_covered)} of the book${cov.length > 1 ? ` (${p0(Math.min(...cov))} to ${p0(Math.max(...cov))} across the skew assumptions)` : ""}. ` : ""}Modelled: Black-76 on the VIX future at an assumed volatility of ${(((CV.assumptions || {}).vovs) || []).filter(fin).map((v) => fx(v, 1)).join(", ") || "three levels"}; Black-Scholes on the index at the VIX times ${fin((CV.assumptions || {}).ndx_over_vix) ? fx(CV.assumptions.ndx_over_vix, 2) : "a fixed multiple"} plus a skew; a ${b30P(CV.spread, 0)} round trip on premium. No listed option price enters these figures.${CV.futures && typeof CV.futures.to === "string" ? (CV.futures.extended && typeof CV.futures.extended.record_to === "string"
      ? ` The VIX futures prices are real: a public record to ${isoNice(CV.futures.extended.record_to)} and Cboe's own settlement files from there to ${isoNice(CV.futures.to)}.`
      : ` The VIX futures prices are real, from a public record that ends ${isoNice(CV.futures.to)}, so the calls are tested to that day.`) : ""}`;
    if (!TR) {
      if (typeof CV.traded_error === "string" && CV.traded_error) { const n = $("#bk-traded-note"); n.hidden = false; n.textContent = "The comparison with Cboe's traded indices could not be read in today's run, so it is left out and not estimated."; }
      return;
    }
    const tc = TR.vix_call, tpu = TR.put, tnames = [];
    const teps = (s) => (s.episodes || []).filter((e) => e && typeof e.name === "string" && typeof e.from === "string" && fin(e.diff));
    [tc, tpu].forEach((s) => teps(s).forEach((e) => { if (!tnames.includes(e.name)) tnames.push(e.name); }));
    const tfind = (s, n) => teps(s).find((e) => e.name === n);
    tnames.sort((a, b) => ((tfind(tc, a) || tfind(tpu, a)).from < (tfind(tc, b) || tfind(tpu, b)).from ? -1 : 1));
    const pts = (v) => (fin(v) ? `${v < 0 ? "\u2212" : "+"}${fx(Math.abs(v) * 100, 1)} pts` : "n/a");
    $("#bk-traded-p").textContent = `Cboe publishes two indices that hold the S&P 500 with this kind of cover, priced from the options that traded. ${tc.index} is ${tc.what}. ${tpu.index} is ${tpu.what}. Each index less the S&P 500 with dividends is what the cover added, in points of return. They are not this sleeve: one-month options, larger budgets, the S&P 500 and not the Nasdaq-100. Compare the pattern, not the size.`;
    fillTable($("#bk-traded"), ["Fall", "Dates", "S&P 500", `${tc.index} less the S&P 500`, `${tpu.index} less the S&P 500`],
      tnames.map((n) => { const a = tfind(tc, n), b = tfind(tpu, n), e = a || b; return [n, `${isoNice(e.from)} to ${isoNice(e.to)}`, b30S(e.base, 0), a ? pts(a.diff) : "n/a", b ? pts(b.diff) : "n/a"]; }), 2);
    const yrs = (x) => (fin(x) ? `${fx(x, 1)} typical years of cost` : null);
    const agree = (t) => (t.agreement && fin(t.agreement.falls) && t.agreement.falls ? `${t.agreement.same_direction} of ${t.agreement.falls}` : null);
    const line = (t, what) => { const r = yrs(t.covid_in_typical_years), m = yrs(t.model_covid_in_typical_years); return `${what} cost ${pts(t.median_year).replace(/^[+\u2212]/, "")} in a typical year and paid in ${t.years_paid} of ${t.years_counted} years${r ? `; the 2020 crash paid back ${r}${m ? `, where the model's sleeve gives ${m.replace(" typical years of cost", "")}` : ""}` : ""}.`; };
    const ag = [agree(tc), agree(tpu)];
    $("#bk-traded-read").textContent = `${line(tc, "In traded prices the VIX calls")} ${line(tpu, "The puts")}${ag[0] || ag[1] ? ` The model and the traded index point the same way in ${ag[0] ? `${ag[0]} falls for the calls` : ""}${ag[0] && ag[1] ? " and " : ""}${ag[1] ? `${ag[1]} for the puts` : ""}.` : ""} Over the whole record the worst loss was ${p0(tc.maxdd.index)} for ${tc.index} and ${p0(tpu.maxdd.index)} for ${tpu.index}, against ${p0(tc.maxdd.base)} for the S&P 500 alone.`;
    $("#bk-traded-note").textContent = `Source: Cboe's index history files, ${tc.index} ${isoNice(tc.from)} to ${isoNice(tc.to)} and ${tpu.index} ${isoNice(tpu.from)} to ${isoNice(tpu.to)}; the S&P 500 with dividends from ${TR.base || "a second source"}. A typical year is the median calendar year of the index less the S&P 500.`;
  }

  /* v0.51: WHAT WOULD HURT. The stated scenarios and the past episodes, at full size, at the call's size, and at
     full size with the index short. Drawn on the brief after the menu; the library's desk has the full tables. */
  function renderBriefStress() {
    const view = $("#view-book"), B = B30();
    if (!view || !B || !Array.isArray(B.scenarios) || !B.scenarios.length) return;
    let sec = $("#bk-hurt-s");
    if (!sec) {
      const anchor = view.querySelector('section.section[aria-labelledby="bk-front-t"]');
      if (!anchor) return;
      sec = h("section", "section");
      sec.id = "bk-hurt-s";
      sec.setAttribute("aria-labelledby", "bk-hurt-t");
      const head = h("div", "section-head"), h2 = h("h2", null, "What would hurt: stated scenarios and past episodes");
      h2.id = "bk-hurt-t";
      head.append(h("p", "eyebrow", "Stress"), h2);
      const pr = h("p", "prose"); pr.id = "bk-hurt-p";
      const t1 = h("div", "tablewrap"), a = h("table", "data"); a.id = "bk-hurt";
      const t2 = h("div", "tablewrap"), e = h("table", "data"); e.id = "bk-hurt-ep";
      t1.append(a); t2.append(e);
      const rd = h("p", "prose"); rd.id = "bk-hurt-read";
      sec.append(head, pr, t1, t2, rd);
      anchor.after(sec);
    }
    const x = B.size, mv = (v) => (fin(v) ? b30S(v, 0) : "n/a");
    $("#bk-hurt-p").textContent = "The scenarios are stated moves in the Nasdaq-100, in these stocks beyond the index, and in long yields, run through each stock's measured sensitivities. They are not forecasts. The episodes are what the same weights did in past sell-offs.";
    fillTable($("#bk-hurt"), ["Scenario", "Nasdaq-100", "Book, fully invested", `At the call's size (${b30P(x, 0)})`, "Fully invested, with the index short"],
      B.scenarios.map((s) => [s.scenario, mv(s.nasdaq), mv(s.book), mv(s.book * x), mv(s.with_nasdaq_hedge)]), 1);
    const E = (B.episodes || []).filter((e) => fin(e.book));
    $("#bk-hurt-ep").parentElement.hidden = !E.length;
    if (E.length) fillTable($("#bk-hurt-ep"), ["Past episode", "Dates", "Nasdaq-100", "Book, fully invested", `At the call's size (${b30P(x, 0)})`],
      E.map((e) => [e.episode, `${isoNice(e.from)} to ${isoNice(e.to)}`, mv(e.nasdaq), mv(e.book), mv(e.book * x)]), 2);
    const worst = B.scenarios.slice().sort((p, q) => p.book - q.book)[0];
    $("#bk-hurt-read").textContent = `Holding less cuts every loss in proportion. The index short removes the market's part of a loss and leaves the part that is specific to these stocks, which is why it helps least where the stocks fall on their own. The worst stated case, ${worst.scenario.toLowerCase().replace(/^ai /, "AI ")}, costs ${b30P(-worst.book, 0)} fully invested and ${b30P(-worst.book * x, 0)} at the call's size.`;
  }

