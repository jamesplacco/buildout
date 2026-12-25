  /* =====================================================================================
     guide.js (v0.18): how to find your way. Every desk opens with what it answers, when to open it and how to read
     it, and ends with the next desk in reading order; a map lays out every desk by group; the band shows how far
     down the desk you are and which section you are in. Sections are numbered so a desk reads in order.
     ===================================================================================== */
  const GUIDE_GROUPS = {"today": "The call: the size the book's limits allow, the hedge beside it, and the engine's baseline.", "record": "What was decided and what happened: the walk-forward record, the ledger of calls, the paper account.", "evidence": "What has been tested, what failed, and whether the buildout pays for itself.", "engine": "How the call is made, which values were chosen by hand, where each number comes from.", "library": "Every other desk, on seven shelves by what it is for: markets, research, studies, tools, models, the engine's internals and the workshop."};
  const DESK_GUIDE = { "execution": {"q": "How does the call become orders, and what stops a bad one?","use": "Before trading the model: which system can send an order and on whose approval, how a ticket is written from the call, mapped to what a Robinhood Agentic account allows and checked, and what the paper account has done.","read": "Who can send an order, then the flow, the mapping (no margin, no shorts, no futures for agents), today's targets in both variants, then every check.","level": "core"}, "home": {"q": "What does this do, how has it done, and how does its author think?","use": "First visit: the call, the record so far, the method in five lines and how to reach the author; everything else is one click deeper.","read": "The call, then the three records (backtest, walk-forward, live) kept apart, then the method.","level": "start"}, "track": {"q": "Has the call earned trust out of sample, and could it have been fitted?","use": "Before believing any number on the site: the walk-forward record net of costs on a point-in-time universe, the hash-chained ledger of live calls, the sizing rule and the named weeks.","read": "The three records first (never mixed); then the policy table net and gross of costs; then survivorship, sizing and the weeks; the ledger last. The tear sheet downloads as a PDF.","level": "start"}, "hedgetest": {"q": "Does a long Treasury position hedge this book, in which regimes, and what does better?","use": "Before adding a bond hedge: the stock-bond correlation by inflation and policy regime since 1962, the alternatives (puts, short Treasuries, gold, cash, a short basket of weak AI names), and a regime-switching rule walked forward.","read": "The tiles say where the bond works and where it fails; then the regime table; then the alternatives in down months; then the walked-forward rule.","level": "core"}, "memos": {"q": "What does each model claim, what would prove it wrong, and what has gone wrong so far?","use": "To judge the reasoning, not the code: one memo per model, then the failure log.","read": "Each memo: thesis, variant perception, evidence, what would prove it wrong, what changed. The failure log lists every error found, what it cost and the fix.","level": "start"}, "levers": {"q": "Where does equity value come from in a leveraged services buyout, and which of the same levers move the AI names?","use": "To underwrite a small-business acquisition lever by lever, check the plan's claims against sources, and read the buildout through the same six levers.","read": "Move the sliders; the bridge shows where the gain comes from and the path shows how leverage's swing shrinks as debt is repaid. Then the claims checked, then the nine names.","level": "core"},"library": {"q": "Where is every desk that is not one of the fifteen the call depends on?","use": "When the desk you want is not in Call, Record, Evidence or Method.","read": "Seven shelves by purpose; each line is a desk and the question it answers.","level": "start"}, "inventory": {"q": "Of everything the engine has tested, what actually survived?","use": "Before trusting any signal on the site: its verdict in one vocabulary, how it was tested, and the desk that ran it.","read": "The counts first; then filter the ledger by verdict. Each row links to its desk.","level": "start"}, "book": {"q": "How much risk does the book actually carry, measured on its own names, and what size do its limits allow?","use": "Open after Today's call: the size the book's limits allow and which one binds, the hedge that would keep every name, and which hedges protected this book on its own days.","read": "The size table first; then the exposures (the semis column is the surprise); then the tail, the hedge test and the stress tables; validation and limits last.","level": "start"}, "futures": {"q": "Do carry and trend in futures still pay after costs, beyond simply holding the markets, and what does the book's Treasury hedge pay to hold today?","use": "Before relying on a trend or carry signal, or when judging the Treasury hedge: whether it pays, whether it has faded since publication, and how Treasury futures did when stocks fell.","read": "The status first (which runs exist); then the results with their verdicts and the growth chart; then the hedge readings and the sell-off table; the validation and limits last.","level": "core"}, "filings": {"q": "Do insiders' trades and the numbers in companies' filings still predict which large US stocks will do better, now that the market has had decades to learn them?","use": "To see the broad test: about five hundred stocks a month, each signal used only once it could have been traded, against random signals and factor tilts; and where the book's companies stand on each signal.","read": "The status first (whether the first real run has happened); then the signals and who found them; then the results, the validation and calibration on synthetic data, and the book's readings.","level": "start"}, "nowcast": {"q": "Do facts published early (TSMC's monthly revenue, hyperscaler capital spending, peers that report first) forecast the book's next reports, and had the market already priced them?","use": "Before a holding reports: what is already known, the walked-forward nowcast with its error, and whether such signals have ever paid on report day.","read": "The next reports first; then the forecasting test against persistence; then the pricing tests, real against random signals; then TSMC month by month and how each report is dated.","level": "start"}, "edges": {"q": "Can a machine invent trading edges from ordinary and unusual data, and how many survive an honest test?","use": "To see the hypothesis factory at work: tens of thousands of candidate edges across world markets and unusual data, the gauntlet, the fake markets and fake signals run beside them, what an independent audit changed, and the few that survive.","read": "The funnel first, real against fake markets at every stage, and the audit's before and after; then the ledger of survivors; then the out-of-sample test on years the search never saw, and the data with its publication lags.","level": "start"},"reasoning": {"q": "How does the engine deduce, induce, abduce and invent, and what survives the test?","use": "When you want the call derived as a proof, or to see whether a famous trader's rule holds on 156 years of data.","read": "The proof first, with the value at which each premise flips the call; then rules found before 1961 and tested after; then the legends on trial, filtered by verdict.","level": "deep"},"methods": {"q": "Which methods does the engine run, with what formula, from which field, and did each pass its test?","use": "As the index to the math: every method with its formula and today's numbers.","read": "Filter by field. Each card gives the formula, the module that runs it, today's value and the out-of-sample evidence.","level": "start"},"crossfield": {"q": "What do actuaries, weather services and big-data platforms know that markets can use?","use": "To see the engine scored like a weather forecast and backtested like a reserve, and every borrowed upgrade with its verdict.","read": "The overlap table first, then the scorecard, the upgrades tried, the tail backtest and the method cards.","level": "deep"},"digest": {"q": "What did this week's evidence say about each question the book turns on?","use": "Open first in the Research group: the latest checked facts, by question, each dated and linked, before the long-run findings.","read": "Filter by question. Each group has the desk's read in one paragraph and the items beneath it; a corrected item says what the checker fixed.","level": "start"},"explained": {"q": "How does the engine decide, in plain English?","use": "First visit to the Method group, or when a term on another desk needs a one-line definition.","read": "One sentence, then one paragraph, then the six stages as a weather service. Drag the replay to any half-year since 1940 to watch the engine make its call from the data it had.","level": "start"},"parameters": {"q": "What has the engine learned, how much of it is there, and what shaped each number?","use": "When auditing the engine: which values are fitted, by which algorithm, on what data, and which were chosen by hand.","read": "Start with the layers in pipeline order, then the inventory: shape, count, optimizer, objective, refit and the desks each object feeds. The set-by-hand table lists every judgment call.","level": "core"},"geometry": {"q": "Does the shape of the market (its risk structure, its factors, its topology) say anything about what comes next?","use": "When a historical analogy or an unconventional signal is proposed and requires a rigorous test.","read": "Start with the era map and today's analogs, then the placebo: random pasts help as much as similar ones. The test table is the verdict.","level": "deep"},"matrix": {"q": "How does the engine run on matrix multiplication, and what does it buy?","use": "To understand the engine's speed, the computation behind the mind's answers, or the implications of Pearl's matrix-multiplication mining for the buildout.","read": "Begin with the tiles, then run the full board in the browser. The table compares each sequential method with its matrix version; the heatmap shows every shock against every holding.","level": "deep"},"portfolio": {"q": "What mix of stocks, Treasuries, gold and cash should the model book hold, and which way of deciding has earned trust?","use": "Open after the Decision engine when the question is the whole mix, the hedge, or how the next ten years could go.","read": "Start with the mix bars, then the regimes and their stock-bond correlation. The policy table and the learner say which process the record supports; the fan and stress tables show the range.","level": "core"},"decision": {"q": "Given everything the engine knows, what exposure should the model book hold, and how far should it trust itself?","use": "Open after Today's call for the single sized call, the regime, the models behind it and their record since 1940.","read": "Read the big number first, then the gate: it says how much of the engine's own optimum reaches the book. Then the drivers and what would flip the call.","level": "start"},"desk": {"q": "What does the engine say the model book should hold today, and why?","use": "Open first each day: the sized call, the three steps behind it, what changed and what would reverse it.","read": "Read the headline and the three steps, then the call board and the limits table. The cards under them say what changed, what would reverse the call and how fresh each input is; research readings that are not part of the logged call sit apart, at the end.","level": "start"},"mind": {"q": "What does the system know about this, and how sure is it?","use": "For a question in plain language that requires the supporting evidence.","read": "Ask a question, then read the evidence on each side with its weight and source, and how fragile the verdict is.","level": "core"},"atlas": {"q": "Which economic series actually drive each other, according to the data?","use": "For linkages estimated from data rather than set by judgment.","read": "Start with the map: each line is a link that survived repeated half-sample tests. Then see what changed in 2022 and what forecasts.","level": "deep"},"ooda": {"q": "Given current data, what action does the book require?","use": "Open after Today's call for proposals, the hedges, and when to look again.","read": "Read the four steps in order: what the data says, what it means, the choice, then proposals. Nothing here is an order.","level": "start"},"noteworthy": {"q": "What trends are moving before they become consensus?","use": "For early themes to monitor, with sources to follow in real time.","read": "Start with the bottom line, then the curve chart: each story's position runs from niche to consensus. Each card lists what to monitor.","level": "core"},"solve": {"q": "Given the evidence and the loss limit, what is the appropriate size?","use": "For a sized allocation that respects a stated loss limit.","read": "Set the limits in the calculator, then review the evidence-supported allocation, the decision boundaries and the width of the safe region.","level": "core"},"positions": {"q": "Is the market pricing each holding rationally, and if not, why?","use": "Open before adding to or trimming a name, to see the growth its price requires.","read": "Look at required growth from the reverse DCF, then how often companies that size have achieved it. Bull and bear cases are in points.","level": "core"},"decide": {"q": "Which decisions fire today, and how close is each to flipping?","use": "Open to see each of seven decisions traced from data to rule to trade.","read": "Each card shows dated inputs, the rule, today's action and confidence. Then check how far the data is from flipping the call.","level": "start"},"games": {"q": "How do other participants' decisions affect the book?","use": "When a crowded trade, the capex race or a market maker could move against the book.","read": "Each section solves one game exactly: the overbuilding equilibrium, crowded-trade dynamics and the information content of order flow.","level": "deep"},"cardroom": {"q": "What decision math does trading borrow from poker and bargaining?","use": "To practice pot odds, Kelly sizing or bargaining calculations by hand.","read": "Each calculator runs the engine's own functions. Start with poker equity and pot odds, then Kelly sizing and the risk of ruin.","level": "deep"},"brain": {"q": "If one thing shocks, where does it travel in the system?","use": "When a driver has moved and its second-order effects on the book are needed.","read": "Start with the map: 34 parts joined by 110 signed links, eleven measured, the rest judged. Shock a node and follow it.","level": "core"},"journal": {"q": "Did past decisions reflect skill or luck?","use": "Log a forecast before the trade, then score it when it closes.","read": "Begin with the scorecard. On the calibration chart, points on the diagonal indicate stated odds matched outcomes; points below indicate overconfidence.","level": "core"},"reading": {"q": "What does the desk read beyond market data, and what does each source change?","use": "When a thesis needs testing against someone who thinks otherwise, or a desk needs a data series that moves before earnings.","read": "The five picks first: each adds a rule to the engine. Then filter by thesis; cards on the other side say what reading would make the desk agree.","level": "start"}, "credit": {"q": "Is private credit, the marginal financier of the AI buildout, under stress, and how would that reach the book?","use": "Open when a BDC gates, a default-rate print lands, or a campus is financed off a tenant's balance sheet: the queue, the discount and the paid-in-kind share, read from Blue Owl's filings.","read": "The four tiles and the call first; then the three gauges (the fill model against the reported fills is the proof of mechanism); then the sector chart, where software is the lowest bar; then the cohort, which says whether Blue Owl is the outlier or the sector; then the scorecard and what would flip it.","level": "core"}, "swans": {"q": "How exposed is the book to rare crashes, and is protection worth its cost?","use": "When sizing for tail risk or judging whether a tail hedge pays for itself.","read": "Start with how fat the tails are versus a normal model, then the compound-growth test of whether the hedge pays.","level": "core"},"bonds": {"q": "If the 10-year and 30-year yields move, what happens to bond ETFs?","use": "Start here to learn how bond prices respond to yields, before the Rates desk.","read": "Move the two yield sliders and watch every Treasury ETF reprice. In the TLT grid, blue is a gain, red a loss, against today.","level": "start"},"rates": {"q": "What is the Treasury curve paying, and who sets its price?","use": "When deciding whether and how to own duration in the current curve.","read": "Start with the curve chart and the carry section. Rising real yields with slipping breakevens is the regime where long bonds stop hedging stocks.","level": "core"},"options": {"q": "What does protection cost, and what does it pay?","use": "When pricing a put or setting a yearly budget for tail insurance.","read": "Build the payoff against the book first. Then assess whether protection is cheap: implied volatility above realized is the premium paid for it.","level": "core"},"hedges": {"q": "Which hedge protects against which kind of selloff?","use": "Open when choosing a hedge for a specific risk, such as an inflation shock.","read": "Start with the matrix: fifteen hedges graded against six scenarios; select any cell for the reasoning. Then size it in the sizing lab.","level": "start"},"making": {"q": "How do market makers earn the spread without holding risk?","use": "To understand trading costs, spreads and the price of liquidity.","read": "Each section is a working model: quoting, adverse selection, square-root execution costs, then a check on whether a passive fill was good.","level": "deep"},"prop": {"q": "Does the trading edge survive costs, and what is the appropriate risk per trade?","use": "When testing a strategy's edge or a funded-account challenge before risking money.","read": "Start with the edge calculator: earnings per trade after costs and trades needed to prove it. Then the challenge simulator and pod shop net returns.","level": "deep"},"securities": {"q": "Which risks does each security carry, and who gets paid first?","use": "Check a security's risks and its job in the book before sizing it.","read": "Start with who gets paid first in the capital structure, then the thirty security cards and their risk drivers.","level": "core"},"insurers": {"q": "Why do insurers matter for AI financing and long bonds?","use": "When tracking long-end bond demand or private credit risk tied to data centers.","read": "Read how an insurer makes money, then the data-center financing chain. Private credit is where stress shows first; six balance sheets come last.","level": "core"},"analysis": {"q": "Which chart signals have actually worked, and what do the filings say?","use": "When checking a technical signal or a company's ratios before acting on either.","read": "Each signal is scored on the asset's own history; the composite weights only signals that worked. Ratios and Piotroski, Altman, Beneish scores come from filings.","level": "core"},"labs": {"q": "Do the trading rules people repeat hold up on 156 years?","use": "When someone cites a moving average, RSI, P/E or seasonal rule as an edge.","read": "Start with today's readings, then each test. The final table lists every p-value, corrected for the many variants tried.","level": "deep"},"deeprl": {"q": "Can an agent trained inside a learned model of the market, on millions of imagined months, size better than rules fit to the real record?","use": "When deep reinforcement learning is proposed for sizing: the world model against its baselines, the agent against holding, the trend rule and the tabular agent since 1940, and the same agent set loose on the AI book it never saw.","read": "The tiles, then the recipe (each step is a check that passed), then the world model's held-out scores, then the record and the exposure path; the book test and the limits last.","level": "deep"}, "ml": {"q": "Can machine learning forecast next year's stock market return?","use": "When a model claims to forecast returns and requires an out-of-sample benchmark.","read": "The scoreboard shows each model out of sample: flexible models lose to the plain average; only the simple ensemble edges it, not yet significantly.","level": "deep"},"reality": {"q": "Do the models' assumptions hold today, and when do conclusions flip?","use": "Open before trusting any model or backtest on the site.","read": "Start with the table of each model's assumptions and whether they hold today. Then see how wrong each can be before the answer changes.","level": "deep"},"edge": {"q": "Where does information edge come from, and what does each source miss?","use": "When choosing which primary sources to read and what to watch in each.","read": "Start with the sources: what each is good for and gets wrong. Then the implied equity risk premium and the story the price needs.","level": "core"},"fundamentals": {"q": "Can the AI builders' cash flow pay for their capex?","use": "When judging whether the buildout is self-funded or depends on outside money.","read": "Key number: the builders' capex against their operating cash flow over twelve months, in the first sentence and the table. Then the depreciation wave and backlog from the filings. The set is the AI builders, not the book.","level": "core"},"findings": {"q": "What does long-run data show that most portfolios ignore?","use": "Start here for the eight research findings that shape the desk's rules.","read": "Each finding gives the claim, the numbers, the method and the caveat, and what it changes. Small samples point a direction; they are not law.","level": "start"},"buyside": {"q": "What did the Oct 21 field manual change on the desk?","use": "When checking the manual's rules, signals and tests against the desk's data.","read": "Start with what the engine changed because of the manual, then where the manual and the data disagree; both figures are shown with the reason.","level": "core"},"physics": {"q": "Is the AI buildout limited by power and construction, not money?","use": "When testing capex plans against grid, turbine and build-time limits.","read": "Start with capex converted to watts, then demand against buildable supply. Megaproject history shows big builds usually run late and over budget.","level": "core"},"theses": {"q": "What are the desk's working theses, and what would prove them wrong?","use": "For each research position with its evidence, hedge and disconfirming data.","read": "Each thesis lists evidence, an expression, a hedge and the data that would change the desk's mind. These are research positions, not recommendations.","level": "core"},"legends": {"q": "What would great investors make of today's data?","use": "For each investor's core rule and its reading of current conditions.","read": "Start with what the council says today, then each legend's idea in plain words and the rule it adds to the engine.","level": "deep"},"lenses": {"q": "Which outside thinkers shaped the engine's rules?","use": "To trace a rule to the framework behind it.","read": "Each lens is one paraphrased line mapped to the rule or view where the engine uses it. A short reference list.","level": "deep"},"field": {"q": "How should a real-world anecdote be tested before it moves the book?","use": "When a supplier, lender or job-site observation seems to signal something early.","read": "Each observation is dated, sourced, and registered before testing, with rival explanations. Nothing here is validated yet; this desk is the method.","level": "deep"},"lab": {"q": "Why does the desk size and hedge the way it does?","use": "When a formula on another desk needs intuition; move the inputs and watch.","read": "Seven interactive toys, each a formula the engine uses. Start with the coin game: it shows leverage, Kelly sizing and ruin in one picture.","level": "deep"},"engine": {"q": "How does the engine run, and what does each number mean?","use": "For the daily run's stages, conventions, system status and roadmap.","read": "Reference. Key rule: a value at date t uses data through t's close, and a decision at t earns returns from t+1.","level": "deep"},"engines": {"q": "What runs each day, and what does each engine read and write?","use": "When tracing a number on the site back to the engine and files behind it.","read": "Reference. Each engine is a pure function of dated files, run daily and isolated, recorded with content hashes. Start with the sources-to-decisions flow.","level": "deep"},"code": {"q": "What does the engine's code look like, and who approves trades?","use": "To read a module or follow the path from question to approved proposal.","read": "Appendix. Start with the path from data to a decision a person approves, then read any module. Nothing here places a trade.","level": "deep"},"agents": {"q": "How was the engine built with Claude and its subagents?","use": "To understand how the system was built and where that method falls short.","read": "Appendix. Start with the lead, researcher and checker roles, then the release numbers and the agents the page can call.","level": "deep"},"appendix": {"q": "What does this term, formula or data source mean?","use": "When a word, number or source on any desk needs a definition.","read": "Reference. Use the glossary and methods first; the model risk register and hard questions say where each model can break.","level": "deep"}};
  // v0.49: the question each of the brief's desks answers, in the brief's words
  const BRIEF_Q = { desk: "What should the book hold today, and why?", book: "How risky is the book, and how much of it do the limits allow?", track: "What would the rule have done, and what has it done live?", explained: "How is the call made?" };
  function guideNext(v) {
    const i = VIEWS.indexOf(v);
    return i >= 0 && i < VIEWS.length - 1 ? VIEWS[i + 1] : null;
  }
  function guideLink(v, cls) {
    const a = h("a", cls, TAB_NAME[v] || v);
    a.href = "#" + v;
    return a;
  }
  // the card under each desk's headline, and the way on at the bottom of the desk
  function buildGuides() {
    VIEWS.forEach((v) => {
      const view = $("#view-" + v), g = DESK_GUIDE[v];
      // v0.45: the line over each headline says where the desk is filed, in the menu's own words. The static
      // eyebrows were written under three earlier menus (Today, Research, Workshop) and no longer matched it.
      const eb = view && view.querySelector(":scope > .vhead > .eyebrow");
      if (eb) {
        const sh = groupOf(v) === "library" ? shelfOf(v) : null;
        [...eb.childNodes].filter((n) => n.nodeType === 3).forEach((n) => n.remove());
        eb.append(document.createTextNode(v === "library" ? "Library" : sh ? `Library · ${sh[1]}` : GROUPS[groupOf(v)].name ? `${GROUPS[groupOf(v)].name} · ${TAB_NAME[v] || v}` : TAB_NAME[v] || v));
      }
      if (!view || !g || view.querySelector(":scope > .dguide") || view.dataset.guide === "off") return;      // v0.38.1: Home is its own front page
      // v0.45: one line under the headline: the question the desk answers. When to open it and
      // how to read it fold under that line; the level badge and the map button went (the map is in the top bar).
      const card = h("aside", "dguide");
      card.setAttribute("aria-label", "About this desk");
      const det = h("details", "dguide-d"), sum = h("summary", "dguide-top");
      sum.append(h("span", "dguide-grp", "This desk answers"), h("span", "dguide-q", g.q), h("span", "dguide-more", "How to read it"));
      const grid = h("dl", "dguide-grid");
      [["Open it when", g.use], ["How to read it", g.read]].forEach(([k, t]) => { const d = h("div"); d.append(h("dt", null, k), h("dd", null, t)); grid.append(d); });
      det.append(sum, grid);
      card.append(det);
      const t7 = view.querySelector(":scope > .t7"), head = view.querySelector(":scope > .vhead, :scope > .hero");
      if (t7) t7.after(card); else if (head) head.after(card); else view.prepend(card);     // v0.23: on the landing page the card follows the call, never splits it
      const nx = guideNext(v);
      if (nx && !view.querySelector(":scope > .dnext")) {
        const foot = h("nav", "dnext");
        foot.setAttribute("aria-label", "Next desk");
        const a = h("a", "dnext-a");
        a.href = "#" + nx;
        a.append(h("span", "dnext-k", !GROUPS[groupOf(nx)].name ? "Next" : groupOf(nx) === groupOf(v) ? `Next in ${GROUPS[groupOf(v)].name}` : `Next: ${GROUPS[groupOf(nx)].name}`), h("b", null, TAB_NAME[nx] || nx), h("span", "dnext-q", (BUILD_CORE && BRIEF_Q[nx]) || (DESK_GUIDE[nx] || {}).q || ""));
        foot.append(a);
        view.append(foot);
      }
    });
  }
  // the map: every desk, by group, with the question it answers
  function buildMap() {
    if ($("#sitemap")) return;
    const dlg = h("div", "sitemap");
    dlg.id = "sitemap"; dlg.hidden = true;
    dlg.setAttribute("role", "dialog"); dlg.setAttribute("aria-modal", "true"); dlg.setAttribute("aria-labelledby", "sitemap-t");
    const box = h("div", "sitemap-box");
    const head = h("div", "sitemap-head");
    head.append(h("p", "eyebrow", "The desk map"), h("h2", null, "Every desk, by the question it answers"));
    head.lastChild.id = "sitemap-t";
    const close = h("button", "btn sitemap-x", "Close");
    close.type = "button";
    close.addEventListener("click", closeMap);
    head.append(close);
    const start = h("div", "sitemap-start");
    start.append(h("span", "flabel", "New here? Read in this order"));
    const ol = h("ol");
    // v0.45: the reading order is the call's own path; the library's desks are on its shelves below
    VIEWS.filter((v) => groupOf(v) !== "library" && DESK_GUIDE[v] && DESK_GUIDE[v].level === "start").forEach((v) => { const li = h("li"); li.append(guideLink(v), h("span", null, " " + DESK_GUIDE[v].q)); ol.append(li); });
    start.append(ol);
    const cols = h("div", "sitemap-cols");
    GROUP_ORDER.filter((gk) => gk !== "library").forEach((gk, gi) => {
      const col = h("section", "sitemap-col");
      col.append(h("h3", null, `${gi + 1} · ${GROUPS[gk].name || TAB_NAME[gk]}`), h("p", "hint", GUIDE_GROUPS[gk] || ""));
      const ul = h("ul");
      GROUPS[gk].views.forEach((v) => {
        const li = h("li", "lvl-" + ((DESK_GUIDE[v] || {}).level || "core"));
        li.append(guideLink(v), h("span", null, (DESK_GUIDE[v] || {}).q || ""));
        ul.append(li);
      });
      col.append(ul);
      cols.append(col);
    });
    // the fifth group: its shelves, each desk by name (the index carries the questions)
    const lib = h("section", "sitemap-lib");
    const lh = h("h3", null, "5 · ");
    const la = h("a", null, "Library"); la.href = CORE ? LIBRARY_HREF + "#library" : "#library";
    lh.append(la);
    lib.append(lh, h("p", "hint", GUIDE_GROUPS.library || ""));
    const shelves = h("div", "sitemap-shelves");
    SHELVES.forEach(([key, name, sub, views]) => {
      const s = h("div", "sitemap-shelf");
      s.append(h("h4", null, name));
      const p = h("p");
      views.forEach((v, i) => { const a = h("a", null, TAB_NAME[v] || v); a.href = CORE ? LIBRARY_HREF + "#" + v : "#" + v; p.append(a); if (i < views.length - 1) p.append(document.createTextNode(" · ")); });
      s.append(p);
      shelves.append(s);
    });
    lib.append(shelves);
    box.append(head, start, cols, lib, h("p", "hint", "Keys: 0 opens this map, 1 to 5 open a group, / searches, ? lists every shortcut."));
    dlg.append(box);
    dlg.addEventListener("click", (e) => { if (e.target === dlg || (e.target.closest && e.target.closest("a"))) closeMap(); });
    dlg.addEventListener("keydown", (e) => { if (e.key === "Escape") { e.preventDefault(); closeMap(); } });
    document.body.append(dlg);
    const btn = $("#map-open");
    if (btn) btn.addEventListener("click", () => openMap(current));
  }
  let mapReturn = null;
  function openMap(v) {
    buildMap();
    const d = $("#sitemap");
    mapReturn = document.activeElement;
    d.querySelectorAll("a").forEach((a) => a.toggleAttribute("aria-current", a.getAttribute("href") === "#" + v));
    d.hidden = false;
    document.documentElement.classList.add("map-open");
    const here = d.querySelector('a[aria-current]') || d.querySelector("a");
    if (here) here.focus();
  }
  function closeMap() {
    const d = $("#sitemap");
    if (!d || d.hidden) return;
    d.hidden = true;
    document.documentElement.classList.remove("map-open");
    if (mapReturn && mapReturn.focus) mapReturn.focus();
  }
  // where you are inside a desk: a thin progress line under the band and the current section's name
  const GPOS = { heads: [], raf: 0 };
  /* v0.47: SNAPSHOT HONESTY. A desk that draws from a snapshot built into the page, and not from a file the daily run
     publishes, says so under its title, in one form everywhere: "Snapshot of <date> · not refreshed daily". The date
     is read from the snapshot itself (its as-of, its build stamp, or the last month of its data). A desk whose daily
     file has loaded shows no badge. Which snapshot each desk draws from is listed in badges.js, a module only the
     library carries; this file holds the registry and draws the badge. */
  const snapStr = (f) => { try { const v = f(); return typeof v === "string" && /^\d{4}-\d{2}/.test(v) ? v : null; } catch (e) { return null; } };
  const SNAP_NOTE = {};        // v0.61: desk -> a function returning a label for a desk that is part daily file and part snapshot, or null
  const SNAP_OF = {};          // desk -> a function returning its snapshot's date, or null when a daily file is on screen (filled by badges.js)
  function snapBadge(v) {
    const view = $("#view-" + v);
    if (!view) return;
    let b = view.querySelector(":scope > .vhead > .snap-badge, :scope > .snap-badge");
    let note = null;
    try { note = SNAP_NOTE[v] ? SNAP_NOTE[v]() : null; } catch (e) { note = null; }
    const d = !note && SNAP_OF[v] ? snapStr(SNAP_OF[v]) : null;
    if (!d && !note) { if (b) b.remove(); return; }
    if (!b) {
      b = h("p", "snap-badge");
      const h1 = view.querySelector("h1");
      if (h1) h1.after(b); else view.prepend(b);
    }
    if (note) {                                    // part of the desk is a published file, part a snapshot: say which
      b.textContent = note;
      b.title = "Part of this desk is drawn from a file the run publishes and part from a snapshot built into the page.";
      return;
    }
    const when = d.length >= 10 ? isoNice(d.slice(0, 10)) : monthNice(d.slice(0, 7) + "-01");
    b.textContent = `Snapshot of ${when} · not refreshed daily`;
    b.title = "This desk is drawn from a snapshot built into the page, not from a file the daily run publishes.";
  }
  function guideOnShow(v) {
    const view = $("#view-" + v), here = $("#sub-here");
    GPOS.heads = view ? [...view.querySelectorAll(":scope > .section > .section-head h2, :scope > section > .section-head h2, :scope > details.desk-more > .section > .section-head h2")] : [];
    if (here) here.textContent = "";
    guideProgress();
    deskbarFor(v);
  }
  function guideHere() {
    const here = $("#sub-here");
    let cur = null;
    for (const x of GPOS.heads) if (x.offsetParent !== null && x.getBoundingClientRect().top < 140) cur = x;      // v0.46: a heading inside a closed fold has no place on the page
    railMark(cur);
    if (!here) return;
    here.textContent = cur ? cur.textContent : "";
    here.hidden = !cur;
  }
  /* v0.46: THE RAIL. On a wide screen a desk's sections sit beside it for the whole read, numbered as they are on the
     page, and the one being read is marked. Before this the list of sections was a block under the headline: it
     pushed the first figure off the first screen and was out of sight for the rest of a desk that can run to
     seventy screens. Each line is the section's own short label (the small line over its heading); the full
     heading is the tooltip. A label that says nothing alone ("Tool", "A") or repeats falls back to the heading. */
  const RAIL = { cur: null };
  function railFor(v) {
    const rail = $("#rail"), page = $("#main"), view = $("#view-" + v);
    // read again in the page's order: the desk may have folded its later sections since guideOnShow listed them
    if (view) GPOS.heads = [...view.querySelectorAll(":scope > .section > .section-head h2, :scope > section > .section-head h2, :scope > details.desk-more > .section > .section-head h2")];
    if (!rail || !page) return;
    const rows = [];
    let n = 0;
    const add = (sec, more) => {
      if (sec.hidden || sec.dataset.briefCut) return;
      if (!more) n += 1;                                   // the number the page prints over the section
      const h2 = sec.querySelector(":scope > .section-head h2[id]"), eb = sec.querySelector(":scope > .section-head > .eyebrow");
      if (h2) rows.push({ n: more ? null : n, h2, more, short: eb ? eb.textContent.replace(/^\s*\d+\s*·\s*/, "").trim() : "" });
    };
    // in the order of the page: its sections, and where it folds the rest (boot.js foldDesk), those under one line
    (view ? [...view.children] : []).forEach((el) => {
      if (el.matches("section.section")) add(el, null);
      else if (el.matches("details.desk-more")) [...el.querySelectorAll(":scope > section.section")].forEach((s) => add(s, el));
    });
    const seen = {};
    rows.forEach((r) => { seen[r.short.toLowerCase()] = (seen[r.short.toLowerCase()] || 0) + 1; });
    rows.forEach((r) => { r.label = r.short.length > 2 && !/^tool\b/i.test(r.short) && seen[r.short.toLowerCase()] === 1 ? r.short : r.h2.textContent.trim(); });
    const on = rows.length >= 2;
    page.classList.toggle("has-rail", on);
    rail.hidden = !on;
    rail.replaceChildren();
    RAIL.cur = null;
    if (!on) return;
    const ol = h("ol", "rail-list");
    let folded = null;
    rows.forEach((r) => {
      if (r.more && r.more !== folded) {
        folded = r.more;
        const li = h("li", "rail-more"), bt = h("button", null, "More on this desk");
        bt.type = "button";
        bt.addEventListener("click", () => { r.more.open = true; r.more.scrollIntoView({ block: "start" }); });
        li.append(bt);
        ol.append(li);
      }
      const li = h("li", r.more ? "rail-sub" : null), a = h("a");
      a.href = "#" + r.h2.id;
      a.dataset.for = r.h2.id;
      if (r.label !== r.h2.textContent.trim()) a.title = r.h2.textContent.trim();
      a.append(h("span", "rail-n", r.n == null ? "" : String(r.n)), h("span", "rail-l", r.label));
      li.append(a);
      ol.append(li);
    });
    const top = h("button", "rail-top", "Back to top");
    top.type = "button";
    top.addEventListener("click", () => window.scrollTo({ top: 0, behavior: calm() ? "auto" : "smooth" }));
    rail.append(h("p", "rail-t", "On this desk"), ol, top);        // the band already names the desk
  }
  function railMark(cur) {
    const rail = $("#rail");
    if (!rail || rail.hidden) return;
    const id = cur ? cur.id : null;
    if (id === RAIL.cur) return;
    RAIL.cur = id;
    rail.querySelectorAll("a[data-for]").forEach((a) => {
      if (a.dataset.for === id) {
        a.setAttribute("aria-current", "location");
        // keep the marked line in sight when the list is taller than the screen, without moving the page
        const top = a.offsetTop - rail.offsetTop, bot = top + a.offsetHeight;
        if (top < rail.scrollTop) rail.scrollTop = Math.max(0, top - 40);
        else if (bot > rail.scrollTop + rail.clientHeight) rail.scrollTop = bot - rail.clientHeight + 40;
      } else a.removeAttribute("aria-current");
    });
  }
  function guideProgress() {
    cancelAnimationFrame(GPOS.raf);
    GPOS.raf = requestAnimationFrame(() => {
      const bar = $("#readbar");
      if (!bar) return;
      const max = document.documentElement.scrollHeight - innerHeight;
      bar.style.transform = `scaleX(${max > 0 ? Math.min(1, Math.max(0, scrollY / max)) : 0})`;
      guideHere();
      deskbarScroll();
    });
  }
  function wireGuide() {
    buildGuides();
    buildMap();
    buildDeskbar();
    addEventListener("scroll", guideProgress, { passive: true });
    addEventListener("keydown", (e) => {
      if (e.key !== "0" || e.metaKey || e.ctrlKey || e.altKey) return;
      const t = e.target;
      if (t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName))) return;
      if (!$("#keys").hidden || (typeof KY === "object" && KY && KY.mode && KY.mode !== "default")) return;
      e.preventDefault();
      const d = $("#sitemap");
      if (d && !d.hidden) closeMap(); else openMap(current);
    });
  }
  // the floating desk bar: the way back, where you are, the map and the way on, following the reader down the desk
  function buildDeskbar() {
    if ($("#deskbar")) return;
    const bar = h("nav", "deskbar");
    bar.id = "deskbar";
    bar.setAttribute("aria-label", "Desk navigation");
    const prev = h("a", "db-prev"), here = h("button", "db-here"), map = h("button", "db-map"), next = h("a", "db-next");
    here.type = "button"; map.type = "button";
    here.title = "Back to the top of this desk";
    here.addEventListener("click", () => scrollTo({ top: 0, behavior: calmMotion() ? "auto" : "smooth" }));
    map.addEventListener("click", () => openMap(current));
    const ic = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    ic.setAttribute("viewBox", "0 0 16 16"); ic.setAttribute("width", "17"); ic.setAttribute("height", "17"); ic.setAttribute("aria-hidden", "true");
    ic.innerHTML = '<path d="M1.5 3.5l4-1.5 5 1.5 4-1.5v10.5l-4 1.5-5-1.5-4 1.5z M5.5 2v10.5 M10.5 3.5V14" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linejoin="round"></path>';
    map.append(ic, h("span", "db-map-l", "All desks"));
    map.setAttribute("aria-label", "All desks");
    bar.append(prev, h("span", "db-sep"), here, h("span", "db-sep"), map, next);
    document.body.append(bar);
  }
  const calmMotion = () => !window.matchMedia || window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  function deskbarFor(v) {
    buildDeskbar();
    const bar = $("#deskbar"), i = VIEWS.indexOf(v), pv = i > 0 ? VIEWS[i - 1] : null, nx = guideNext(v);
    const prev = bar.querySelector(".db-prev"), next = bar.querySelector(".db-next"), here = bar.querySelector(".db-here");
    prev.replaceChildren(h("span", null, "←"), h("span", "db-label", pv ? TAB_NAME[pv] : ""));
    prev.href = pv ? "#" + pv : "#desk";
    prev.hidden = !pv;
    prev.setAttribute("aria-label", pv ? `Previous desk: ${TAB_NAME[pv]}` : "");
    next.replaceChildren(h("span", "db-label", nx ? TAB_NAME[nx] : ""), h("span", null, "→"));
    next.href = nx ? "#" + nx : "#desk";
    next.hidden = !nx;
    next.setAttribute("aria-label", nx ? `Next desk: ${TAB_NAME[nx]}` : "");
    here.replaceChildren(h("b", null, TAB_NAME[v] || v), h("small", null, ""));
    deskbarScroll();
  }
  function deskbarScroll() {
    const bar = $("#deskbar");
    if (!bar) return;
    // shown past the hero while reading back up or resting; tucked away while scrolling down, so it never sits on content
    const y = scrollY, down = y > (deskbarScroll.lastY || 0) + 4, up = y < (deskbarScroll.lastY || 0) - 4;
    if (down) deskbarScroll.tucked = true; else if (up) deskbarScroll.tucked = false;
    deskbarScroll.lastY = y;
    const nearEnd = y + innerHeight > document.documentElement.scrollHeight - 240;
    const show = y > 420 && (!deskbarScroll.tucked || nearEnd) && !document.body.classList.contains("printing");
    bar.classList.toggle("show", show);
    bar.setAttribute("aria-hidden", show ? "false" : "true");
    bar.querySelectorAll("a, button").forEach((x) => { x.tabIndex = show ? 0 : -1; });
    const sm = bar.querySelector(".db-here small"), here = $("#sub-here");
    if (sm) sm.textContent = here && here.textContent ? here.textContent : (DESK_GUIDE[current] || {}).q || "";
  }
