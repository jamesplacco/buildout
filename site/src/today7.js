  /* =====================================================================================
     today7.js (v0.7): the first screen answers five questions (what changed, why it matters to the book,
     what the choices are, what would reverse the call, and whether to trust it), plus the shared helpers
     for the hedge policy and the one effective fundamentals dataset.
     ===================================================================================== */
  function hedgeLineInfo() {
    const H = readF().hedge || {}, status = H.status || (fin(H.line) ? "ok" : "unavailable");
    const boot = H.bootstrap || null;
    const band = boot && fin(boot.cut_p05) && fin(boot.cut_p95) ? [boot.cut_p05, boot.cut_p95] : H.zone_full || H.zone || null;
    return { line: status === "ok" && fin(H.line) ? H.line : null, status, band, lo: band ? band[0] : 0.0275, boot, trained: H.trained_through || null, holdout: H.holdout || null };
  }
  // the stock-bond state: the engine's own label (it has the history the hysteresis needs), else the snapshot reading
  function hedgeStateNow(I) {
    const lab = LIVE.macro && LIVE.macro.latest && LIVE.macro.latest.regime;
    if (I.corr.live && ["hedging", "neutral", "amplifying"].includes(lab)) return lab;
    return stockBondState([I.corr.v], "neutral")[0];
  }
  function tltNow(I) {
    const HL = I.HL || hedgeLineInfo(), S = LIVE.report && LIVE.report.summary;
    return tltDecision(hedgeStateNow(I), fin(I.infl.avg36) ? I.infl.avg36 / 100 : null, HL.line, HL.status, S && fin(S.hedge_ratio_now) && S.hedge_ratio_now > 0 ? S.hedge_ratio_now : null, POLICY7.hedge.maxRatio);
  }
  function sizeBindingTxt() {
    const d = LIVE.report && LIVE.report.decision && LIVE.report.decision.size;
    const names = { vol_target: "the volatility target binds", drawdown_cap: "the drawdown cap binds", max_gross: "the 1.5x leverage cap binds" };
    return d && d.binding ? names[d.binding] || d.binding : "the smallest of the volatility target and the drawdown cap; Kelly checks the edge";
  }

  /* ---------- one effective fundamentals dataset ---------- */
  const FUND_BASE = FUND.rows.map((r) => Object.assign({}, r));
  function applyEffectiveFund() {
    FUND.rows = effectiveFund(FUND_BASE, LIVE.capexTTM || null);
    const n = FUND.rows.filter((r) => r.refreshed).length;
    FUND.note = n ? `${n} compan${n > 1 ? "ies" : "y"} updated from newer SEC filings` : "";
    return n;
  }

  /* ---------- the first screen ---------- */
  function latestDataDate() {
    const ds = [];
    const I = inputs();
    [I.vix, I.corr, I.hy, I.oil, I.real].forEach((o) => { if (o && o.live && isoOk(o.d)) ds.push(o.d); });
    return ds.length ? ds.sort().slice(-1)[0] : "2026-10-23";
  }
  function todayChanges(I, TD) {
    const HL = I.HL, out = [];
    const st = TD.gates.state.value;
    out.push({ id: "corr", k: "obs", what: `Stocks and bonds ${st === "amplifying" ? "are moving together" : st === "hedging" ? "are moving opposite" : "have no clear relationship"}`,
      v: `correlation ${sgn2(I.corr.v)}`, d: I.corr.live ? isoNice(I.corr.d) : monthNice(I.corr.d), live: I.corr.live,
      why: `${I.corr.what}. Long-bond hedge: ${TD.status !== "ok" ? "unavailable" : TD.on ? "on" : "off"} under the bond-hedge rule (hedge.tlt.v2). It returns at a correlation of −0.10 or lower (${fx(Math.max(0, I.corr.v + 0.1), 2)} away).`, href: "#d-duration" });
    const inBand = HL.band && I.infl.avg36 / 100 >= HL.band[0] && I.infl.avg36 / 100 <= HL.band[1];
    out.push({ id: "infl", k: inBand ? "est" : "obs", what: inBand ? "Inflation is in the 2.75 to 4.25% zone where 156 years of data cannot say whether bonds hedge" : I.infl.avg36 / 100 < HL.lo ? "Inflation is below the band: bonds hedged most months at this level" : "Inflation is above the band",
      v: `${pctPts(I.infl.avg36)} over 36 months${HL.band ? `; band ${fx(HL.band[0] * 100, 2)} to ${fx(HL.band[1] * 100, 2)}%` : ""}`, d: monthNice(I.infl.d), live: I.infl.live,
      why: `The bond hedge's inflation test ${TD.gates.inflation.status === "ok" ? (TD.gates.inflation.pass ? "passes" : "fails") : "is not applied"}: the hedge needs the correlation and inflation both on its side.`, href: "#fi-hedge" });
    let third = null;
    try {
      const near = rocRows().filter((x) => !x.row.meanReverting && x.at13.state === "line" && x.at13.esc && fin(x.at13.weeks)).sort((a, b) => a.at13.weeks - b.at13.weeks)[0];
      if (near && near.at13.weeks <= 26) third = { id: "roc", k: "est", what: `${rocPlain(near.row, true)} is heading for a rule line`, v: `${fmtRocLevel(near.row, near.at13.at)} in ${durTxt(near.at13.weeks)} at the 13-week pace`, d: isoNice(near.r.date), live: !!near.r.live,
        why: `Crossing it reads "${near.at13.label}". A straight-line projection, not a forecast of the date.`, href: "#roc-title" };
    } catch (e) { third = null; }
    if (!third) {
      const ratio = I.capexTTM / I.ocfTTM, fresh = FUND.rows.filter((r) => r.refreshed).length;
      third = { id: "capex", k: "obs", what: fresh ? "New filings changed the builders' cash coverage" : "The five builders spend most of their cash flow on capex",
        v: `${pct0(ratio)} of operating cash flow`, d: FUND.as_of.replace("SEC filings through ", ""), live: fresh > 0,
        why: "AI equity scenarios: the capex-digestion signal is on above 80%; the reasoner weighs it.", href: "#fu-t-title" };
    }
    out.push(third);
    return out;
  }
  // previous values: what each headline read at the last data date this browser saw, so a change shows its "was"
  function todayCompare(items, asof) {
    // v0.47: only readings from the daily files are stored and compared. The page draws once from its shipped
    // snapshot before the daily files arrive; storing that first draw made every new visitor's page report a
    // "change since Oct 23" between two different series (a 36-month correlation against a 63-day one).
    const liveItems = items.filter((c) => c.id && c.live);
    if (!liveItems.length) return { prev: null, note: "These are the readings shipped with this version; the daily files have not loaded, so no change is shown." };
    let hist = LS.get("bo-today-hist2", []);
    if (!Array.isArray(hist)) hist = [];
    hist = hist.filter((e) => e && isoOk(e.asof) && e.vals && typeof e.vals === "object");
    const vals = {};
    liveItems.forEach((c) => { vals[c.id] = c.v; });
    const prev = hist.filter((e) => e.asof < asof).sort((a, b) => b.asof.localeCompare(a.asof))[0] || null;
    hist = hist.filter((e) => e.asof !== asof).concat([{ asof, vals }]).sort((a, b) => a.asof.localeCompare(b.asof)).slice(-12);
    LS.set("bo-today-hist2", hist);
    if (!prev) return { prev: null, note: `First look at data through ${isoNice(asof)} in this browser. Next time, each line shows what it read before.` };
    const moved = Object.keys(vals).filter((k) => prev.vals[k] != null && prev.vals[k] !== vals[k]).length;
    return { prev, note: moved ? `${moved} of ${Object.keys(vals).length} headlines moved since ${isoNice(prev.asof)}.` : `Quiet: nothing on this screen moved since ${isoNice(prev.asof)}. No action is a decision too; the policies above still hold.` };
  }
  function renderToday7() {
    const box = $("#today7");
    if (!box) return;
    const I = inputs(), TD = tltNow(I), HL = I.HL;
    // the answer to the headline question
    const st = TD.gates.state.value, ans = $("#t7-answer");
    ans.replaceChildren();
    // v0.31: the answer leads with the decision and its one reason, then the hedge in one sentence; the rest lives on the desks behind it
    const BC = typeof bookCall === "function" && typeof DX19 !== "undefined" && DX19 && DX19.now ? bookCall(DX19.now) : null;
    if (BC) {
      const B = BC.B, P = B.hedges && B.hedges.policies;
      const M = BC.menu;
      // v0.36: the reasoning as three numbered steps, then the hedge, then what would change it
      const S0 = B.sizes, L0 = B.limits;
      ans.append(h("p", "t7-lede", `Why, in three steps:`));
      const ol = h("ol", "t7-steps");
      const li = (strong, text, ev) => { const x = h("li"); x.append(h("strong", null, strong + " "), document.createTextNode(text + " ")); if (ev) x.append(evTag(ev)); ol.append(x); };
      if (BUILD_CORE) {            // v0.49: the brief's wording
        const dd = B.at_full.drawdown95, bindTxt = BRIEF_LIMIT[BC.binding] || BC.bindingName;
        li("Fully invested, the book is too risky.", `These are nine AI stocks that rise and fall together. At full size a bad year would cost about ${pctPlain(dd, 0)}, against a limit of ${pctPlain(L0.max_drawdown, 0)}. Volatility (${pctPlain(B.risk.vol, 0)} against ${pctPlain(L0.vol_target, 0)}) and the loss in a bad month (${pctPlain(B.tail.es95.governing, 0)} against ${pctPlain(L0.es_budget, 0)}) are over their limits too. The tightest is ${bindTxt}: it allows ${pct0(BC.size)}.`, null);
        li("No forecast justifies a different size.", "Tested on every month since 1940, timing the market did not beat simply holding. So the size comes from the risk limits, not from a view on where prices go next.", null);
        if (M) li("There are two ways to get inside the limits.", `Hold ${pct0(M.lo.gross)} and keep the rest in cash. Or hold ${M.hi.gross >= 1 - 1e-9 ? "all of it" : pct0(M.hi.gross)} and short Nasdaq-100 futures worth ${pct0(M.hi.short)} of NAV. Both carry about the same risk${fin(M.hi.vol) ? ` (${pctPlain(M.hi.vol, 0)} volatility)` : ""}. The first is a smaller bet on the market. The second is a bet that these nine stocks beat the index. Which to hold is the manager's choice.`, null);
      } else {
        li("At full size the book breaks its risk limits.", `Measured on the nine names' own daily prices since ${B.from.slice(0, 4)}: its average loss in the worst 5% of months is ${pctPlain(B.tail.es95.governing, 0)} against a ${pctPlain(L0.es_budget, 0)} budget, its volatility ${pctPlain(B.risk.vol, 0)} against ${pctPlain(L0.vol_target, 0)}, and a bad year (95th percentile) ${pctPlain(B.at_full.drawdown95, 0)} down against a ${pctPlain(L0.max_drawdown, 0)} cap. The drawdown cap is the tightest: it allows ${xx(S0.drawdown_cap)}.`, "obs");
        li("Nothing argues for a different size.", `The decision engine, tested on every month since 1940, finds no evidence that timing beats holding, and the one sizing rule with support (cut exposure when volatility is high; its gain comes from two crashes, 2000 and 2008, a thin record) is not adopted: on the book's own record it did worse than holding${B.vol_rule && B.vol_rule.book && B.vol_rule.book.headline && fin(B.vol_rule.book.headline.exposure_now) ? `, and today it reads ${xx(B.vol_rule.book.headline.exposure_now)} for the book, a reading beside the limits` : ""}. So the limits, not a forecast, set the size.`, "obs");
        if (M) li("There are two ways to meet the limits.", `Cut to ${xx(M.lo.gross)}, or hold ${xx(M.hi.gross)} and short ${pct0(M.hi.short)} of NAV in Nasdaq-100 futures; every mix in between also works${fin(M.hi.vol) ? `, and all run near ${pctPlain(M.hi.vol, 0)} volatility` : ""}. The first is a smaller bet on the market; the second is a bet that these nine names beat the index. Which bet to hold is the PM's call.`, null);
      }
      ans.append(ol);
      const hp = h("p", "t7-hedge");
      if (BUILD_CORE) hp.append(h("strong", null, "Why not bonds. "), document.createTextNode(`${st === "amplifying" ? "Treasuries have stopped offsetting stock losses: lately the two have moved together." : st === "hedging" ? "Treasuries are offsetting stock losses at the moment, but not reliably enough to hold." : "Treasuries are not reliably offsetting stock losses: lately the two show no clear relationship."}${P ? ` On this book since ${B.hedges.from.slice(0, 4)}, a bond hedge removed ${pct0(P.bond_when_it_hedges.variance_cut)} of the risk. A Nasdaq-100 short removed ${pct0(P.nasdaq_beta.variance_cut)}.` : ""}`));
      else hp.append(h("strong", null, "Why not bonds. "), document.createTextNode(`${st === "amplifying" ? "Bonds have not been hedging: stocks and bonds have moved together" : st === "hedging" ? "Bonds are hedging stocks at the moment, but" : "Whether bonds hedge is unproven"} (${I.corr.what}: ${sgn2(I.corr.v)})${P ? `, and on the book's own days since ${B.hedges.from.slice(0, 4)} a bond hedge cut its variance ${pct0(P.bond_when_it_hedges.variance_cut)} against ${pct0(P.nasdaq_beta.variance_cut)} for a Nasdaq-100 short` : ""}. `), evTag("obs"));
      ans.append(hp);
      const cp = h("p", "t7-change");
      if (BUILD_CORE) cp.append(h("strong", null, "What would change the call. "), document.createTextNode("The size goes up when the book's risk falls back inside its limits. Bonds return as the hedge when they move opposite to stocks again and inflation cools."));
      else cp.append(h("strong", null, "What would change it. "), document.createTextNode(`The size rises if the book's volatility or tail falls back inside its limits at full size, or if the engine's evidence gate opens; it falls if a limit tightens. Bonds come back as the hedge if the stock-bond correlation turns negative (below ${sgn2(-0.10)}) with inflation easing.`));
      ans.append(cp);
    } else {
      const lead = TD.status !== "ok" ? "Would bonds hedge the book? Unknown today." : TD.on ? "Would bonds hedge the book? Reliable enough to hold." : st === "amplifying" ? "Would bonds hedge the book? Not in this regime." : "Would bonds hedge the book? Unproven.";
      ans.append(h("strong", null, lead + " "), document.createTextNode(`${I.corr.what}: ${sgn2(I.corr.v)}. `), evTag("obs"));
    }
    const Bs = typeof B30 === "function" ? B30() : null;
    // v0.47: which decision this is and when it governs (New York date); and a failing data check is named, not counted
    const dNew = BC && BC.decision, dNow = typeof decisionInForce === "function" ? decisionInForce(nyToday()) : null;
    const inForce = !dNew ? "" : dNew.governs_from > nyToday() ? `decision ${dNew.id} takes effect ${isoNice(dNew.governs_from)}${dNow ? `; in force today: decision ${dNow.id} (${xx(dNow.call.size)})` : ""} · ` : `decision ${dNew.id}, in force since ${isoNice(dNew.governs_from)} · `;
    const chk = LIVE.status && Array.isArray(LIVE.status.checks) ? LIVE.status.checks : null, failing = chk ? chk.filter((c) => !c.ok && c.level !== "warn") : [], warned = chk ? chk.filter((c) => !c.ok && c.level === "warn") : [];
    if (BUILD_CORE) $("#t7-status").textContent = `${Bs && Bs.asof ? `Prices through ${isoNice(Bs.asof)} · ` : ""}${!dNew ? "" : dNew.governs_from > nyToday() ? `decision ${dNew.id} takes effect ${isoNice(dNew.governs_from)}${dNow ? ` (in force today: ${pct0(dNow.call.size)} of full size)` : ""} · ` : `decision ${dNew.id}, in force since ${isoNice(dNew.governs_from)} · `}${chk ? `${chk.length - failing.length - warned.length} of ${chk.length} data checks pass${failing.length ? `, ${failing.length} failing` : ""}` : ""}`.replace(/ · $/, ""); else
    $("#t7-status").textContent = `${Bs && Bs.asof ? `Call on prices through ${isoNice(Bs.asof)} · ` : ""}${inForce}market data to ${isoNice(latestDataDate())}${chk ? ` · ${chk.length - failing.length - warned.length} of ${chk.length} data checks pass${failing.length ? ` (failing: ${failing.map((c) => c.name).join("; ")})` : ""}${warned.length ? `${failing.length ? "," : " ·"} ${warned.length} warning${warned.length === 1 ? "" : "s"}` : ""}` : ""}`;
    // one governing size, and the other rules named as cross-checks so the desks cannot seem to disagree
    const sz = $("#t7-sizing");
    if (sz) {
      sz.replaceChildren();
      try {
        const N = typeof DX19 !== "undefined" && DX19 && DX19.now ? DX19.now : null;
        const R0 = RZ_LAST || runReasoner(false), opt = R0 && R0.alts && R0.alts.optimal;
        const byVol = Math.min(0.2 / ((1.1 * I.vxn.v) / 100), 1.5);
        const BC = N && typeof bookCall === "function" ? bookCall(N) : null;
        if (BC) {
          const S = BC.B.sizes;
          sz.append(h("strong", null, `One call: ${xx(BC.size)}. `), document.createTextNode(`The decision engine holds the ${xx(N.exposure)} baseline (no evidence for any other size); the book's own limits, measured on its names' prices, allow ${xx(S.es_budget)} (expected shortfall), ${xx(S.vol_target)} (volatility) and ${xx(S.drawdown_cap)} (drawdown), and the smallest is the size. ${BC.menu ? `Or keep every name at full size and short ${pct0(BC.menu.hi.short)} of NAV in Nasdaq-100 futures. ` : BC.keep != null ? `Or keep every name at full size and short ${pct0(BC.keep)} of NAV in Nasdaq-100 futures. ` : ""}`));
          const cross = [];
          if (opt) cross.push(`scenario solver ${xx(opt.port[0])}${fin(R0.robust_share) ? ` (optimal in ${pct0(R0.robust_share)} of assumption pairs)` : ""}`);
          if (N.hedge && /trend (on|off)/.test(N.hedge.context)) cross.push(`10-month trend rule ${/trend on/.test(N.hedge.context) ? "on" : "off"}`);
          if (cross.length) sz.append(document.createTextNode(`Cross-checks: ${cross.join("; ")}. `));
          sz.append(evTag("obs"));
        } else if (N) {
          const cross = [`volatility rule ${xx(byVol)}`];
          if (opt) cross.push(`scenario solver ${xx(opt.port[0])}${fin(R0.robust_share) ? ` (optimal in ${pct0(R0.robust_share)} of assumption pairs)` : ""}`);
          if (N.hedge && /trend (on|off)/.test(N.hedge.context)) cross.push(`10-month trend rule ${/trend on/.test(N.hedge.context) ? "on" : "off"}`);
          const bb = typeof bookBeta === "function" ? bookBeta() : NaN;
          sz.append(h("strong", null, "Cross-checks, not the call: "), document.createTextNode(cross.join("; ") + `. The call is the decision engine's gated output; the other rules are shown so no desk can seem to disagree with it.`));
          if (fin(bb)) sz.append(document.createTextNode(` In book terms: the engine sizes the index, and the model book's weighted beta is about ${fx(bb, 2)} on measured betas, so ${xx(N.exposure)} of the book is about ${fx(bb * N.exposure, 1)}x market beta plus an unsized AI factor (the Fundamentals desk measures the factor betas when the book run has data). `), evTag("est"));
        }
      } catch (e) { /* the sizing line is optional */ }
    }
    // what changed and why it matters
    const ch = $("#t7-changes"), items = todayChanges(I, TD), cmp = todayCompare(items, latestDataDate());
    ch.replaceChildren();
    items.forEach((c) => {
      const li = h("li"), top = h("div", "t7-what");
      top.append(h("strong", null, c.what), evTag(c.k, c.live ? "latest available" : "as shipped with this version"));
      const a = h("a", null, "Details →"); a.href = c.href;
      const v = h("span", "t7-v num", `${c.v} · ${c.d}`), was = cmp.prev && cmp.prev.vals[c.id];
      if (c.live && was && was !== c.v) v.append(h("span", "t7-was", ` · was ${was} on ${isoNice(cmp.prev.asof)}`));
      li.append(top, v, h("span", "t7-why", c.why), a);
      ch.append(li);
    });
    const q = $("#t7-quiet");
    if (q) q.textContent = cmp.note;
    const R = RZ_LAST || runReasoner(false);
    // what would reverse it
    const rv = $("#t7-reverse");
    rv.replaceChildren();
    const rows = [[`Long-bond hedge back on`, `stock-bond correlation at −0.10 or below (now ${sgn2(I.corr.v)}, ${I.corr.short})${fin(HL.line) ? ` and 36-month inflation below ${fx(HL.line * 100, 2)}%` : ""}`],
      ["A larger size", "the book's volatility, tail and one-year drawdown back inside their limits at a larger size, or the engine's evidence gate opening"]];
    const top = R.voi && R.voi.signals[0];
    if (top && top.evsi_bp > 1) rows.push(["Most worth learning", `${top.name}: ${fx(top.evsi_bp, 0)}bp of certainty-equivalent return over three months`]);
    rows.forEach(([k, v]) => { const li = h("li"); li.append(h("b", null, k), h("span", null, v)); rv.append(li); });
    // can I trust it
    const tr = $("#t7-trust");
    tr.replaceChildren();
    const pend = String(readF().panel.end || "");
    const fresh = [["Market data", I.vix.live ? isoNice(I.vix.d) : "as of Oct 23, 2026"], ["Research", `monthly panel to ${/^\d{4}-\d{2}$/.test(pend) ? monthNice(pend + "-01") : pend}; inflation line ${HL.status === "ok" ? "validated" : HL.status.replace(/_/g, " ")}`],
      ["Filings", FUND.note || FUND.as_of], ["The call's prices", Bs && Bs.asof ? `public daily closes through ${isoNice(Bs.asof)}, validated before sizing (the book step)` : "model book, as shipped"]];
    if (LIVE.report && LIVE.report.summary) fresh.push(["Cross-check run", `Databento, ${isoNice(LIVE.report.summary.as_of)}${adjTxt(LIVE.report.summary.adjustments)}; it does not set the call`]);
    fresh.forEach(([k, v]) => { const li = h("li"); li.append(h("b", null, k), h("span", null, v)); tr.append(li); });
    // v0.47: the library's put, credit and inflation rules, read on today's data and kept apart from the call. None
    // is in the ledger, the record or the paper account; a rule whose input is not from today's files is left out.
    const rr = $("#t7-research"), rc = $("#t7-research-card");
    if (rr && rc) {
      rr.replaceChildren();
      const ds = typeof decisions === "function" ? decisions() : [], dt = ds.find((d) => d.id === "d-tail"), dc = ds.find((d) => d.id === "d-credit");
      const plain = { "Buy protection: HYG puts or CDX HY": "buy credit protection (puts on the high-yield bond fund, HYG, or the high-yield default-swap index, CDX HY)", "Monetize half the protection": "sell half of any credit protection held", "No protection needed": "no credit protection needed" };
      const lc0 = (s) => s.charAt(0).toLowerCase() + s.slice(1);
      const rowsR = [];
      if (dt && I.vix.live) rowsR.push(["Index puts", `The put rule reads: ${lc0(dt.act)} (VIX ${fx(I.vix.v, 1)} on ${isoNice(I.vix.d)}, ${fx(I.term.v, 2)} times its three-month reading; the rule says to sell puts in stages once the VIX passes 30 or stands above its three-month reading). The book holds no puts.`]);
      if (dc && I.ccc.live && I.hy.live) rowsR.push(["Credit protection", `The credit rule reads: ${plain[dc.act] || lc0(dc.act)} (lowest-rated spread ${pctPts(I.ccc.v)}, high-yield spread ${pctPts(I.hy.v)}, ${isoNice(I.ccc.d)}). The book holds none.`]);
      if (I.infl.live) rowsR.push(["Inflation sleeve", `The sleeve rule reads: ${I.infl.avg36 >= I.lineAt ? "8% of the book, half gold and half energy" : "2% of the book"} (36-month inflation ${pctPts(I.infl.avg36)}, ${monthNice(I.infl.d)}; back to 2% below 2.75% with Brent below $${fx(1.3 * I.oilAvg5, 0)}). The book holds no sleeve.`]);
      rowsR.forEach(([k, v]) => { const li = h("li"); li.append(h("b", null, k), h("span", null, v)); rr.append(li); });
      rc.hidden = !rowsR.length;
    }
    if (typeof renderLanding === "function") renderLanding();   // the call board, the stages and the counts read the same inputs
  }

  // how corporate actions were handled: the vendor's factors, or the free public table with estimated bond income
  function adjTxt(a) {
    if (!a || typeof a !== "object" || typeof a.source !== "string") return "";
    if (a.source === "databento") return "; splits and dividends from Databento";
    if (a.source === "public") return "; splits from the public table, stock dividends left out, bond-fund income estimated";
    return "";
  }
  function renderPolicyLive() {
    const box = $("#pol-live");
    if (!box) return;
    const r = LIVE.report, d = r && r.decision, S = r && r.summary;
    if (!d || !S) { box.replaceChildren(h("p", null, "The engine's decision record (inputs with dates, policy outputs, binding constraints and anything blocked) appears here after a book run. The model book needs the Databento key; until then the page applies the same policies to its snapshot.")); return; }
    const hd = d.hedge || {}, sz = d.size || {}, lim = d.limits || {};
    box.replaceChildren(h("p", null, `Databento cross-check run of ${isoNice(d.as_of)}, not the engine that sets the call (the call is on the Book risk desk): TLT ${hd.status !== "ok" ? "unavailable" : hd.on ? `on at ${fx(hd.ratio, 2)}x` : "off"}, stock-bond state ${(hd.gates && hd.gates.state && hd.gates.state.value) || "n/a"}; this run's equity scale ${xx(sz.scale)} with ${(sz.binding || "n/a").replace(/_/g, " ")} binding; total gross ${xx(lim.total_gross)}${(lim.binding || []).length ? ` (capped by ${lim.binding.join(", ").replace(/_/g, " ")})` : ""}. Effective risk contributors ${fx(S.effective_risk_contributors, 1)}; effective independent bets ${fx(S.effective_independent_bets, 2)}. ${d.blocked && d.blocked.length ? "Blocked: " + d.blocked.join("; ") + "." : "Nothing blocked."} Trials counted for the deflated Sharpe: ${S.trials_counted || "n/a"} (the deflation covers the variants tried on this book; it cannot deflate the choice of the nine names).${adjTxt(S.adjustments) ? ` Prices: ${adjTxt(S.adjustments).slice(2)}.` : ""}`));
  }

  /* v0.50: THE RECENT CALLS. A reader of today's call wants to know whether it moved. The last eight entries of the
     ledger, newest first: when each took effect, the prices it was made on, the size, the hedged alternative, and
     the change from the call before. Drawn on the brief, under the call. */
  function renderRecentCalls() {
    const root = $("#today7"), T = typeof T38 === "function" ? T38() : null;
    const E = T && T.ledger && Array.isArray(T.ledger.entries) ? T.ledger.entries.filter((e) => e && e.call && fin(e.call.size)) : [];
    if (!root || E.length < 2) return;
    let box = $("#t7-recent");
    if (!box) {
      box = h("div", "t7-recent"); box.id = "t7-recent";
      const h2 = h("h2", "t7-recent-t", "The recent calls"), p = h("p", "t7-sizing"), tw = h("div", "tablewrap"), tb = h("table", "data");
      p.id = "t7-recent-p"; tb.id = "t7-recent-tb";
      tw.append(tb); box.append(h2, p, tw);
      root.append(box);
    }
    const n = Math.min(8, E.length), last = E.slice(-n), prior = E.slice(-n - 1, -1);
    const sizes = E.slice(-20).map((e) => e.call.size);
    const lo = Math.min(...sizes), hi = Math.max(...sizes);
    $("#t7-recent-p").textContent = `Each row is one entry in the ledger, written before the session it applies to. Over the last ${sizes.length} calls the size has ranged from ${pct0(lo)} to ${pct0(hi)} of full size.`;
    const rows = last.map((e, i) => {
      const c = e.call, prev = E.length > n ? prior[i] : last[i - 1], d = prev ? Math.round(c.size * 100) - Math.round(prev.call.size * 100) : null;
      return [isoNice(governsFrom(e)), isoNice(e.data_asof), pct0(c.size), c.menu_high && fin(c.menu_high.short) ? `${pct0(c.menu_high.short)} of NAV` : "none",
        (typeof BRIEF_LIMIT !== "undefined" && BRIEF_LIMIT[c.binding] ? BRIEF_LIMIT[c.binding].replace(/^the /, "") : c.binding || ""), d === null ? "" : d === 0 ? "unchanged" : `${d > 0 ? "+" : "\u2212"}${Math.abs(d)} pt${Math.abs(d) === 1 ? "" : "s"}`];
    }).reverse();
    fillTable($("#t7-recent-tb"), ["In force from", "Prices through", "Share held", "Or all of it, short", "Set by", "Change"], rows, 2);
  }

