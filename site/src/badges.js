  /* =====================================================================================
     badges.js (v0.47): which snapshot each library desk draws from, for the badge under its title ("Snapshot of
     <date> · not refreshed daily", guide.js snapBadge). Each entry returns the snapshot's own date (its as-of, its
     build stamp, or the last month of its data), or null when the desk is showing a file the daily run publishes.
     Four snapshots carry no date of their own; BUILT holds the day each was generated, and the snapshot scripts
     should write one. Only the library carries this module: the core page has none of these desks.
     ===================================================================================== */
  (() => {
    const BUILT = { snap14: "2026-11-13", snap15: "2026-10-24", snap21: "2026-10-27", snap28: "2026-10-26" };
    Object.assign(SNAP_OF, {
      atlas: () => (LIVE.atlas ? null : ATLAS_SNAP.as_of),
      brain: () => (LIVE.brain ? null : BRAIN_SNAP.state.eq.month),
      buyside: () => (LIVE.buyside ? null : BUY_SNAP.latest.month),
      ooda: () => (LIVE.ooda ? null : OODA_SNAP.as_of),
      positions: () => (LIVE.ooda ? null : OODA_SNAP.as_of),
      findings: () => (LIVE.research ? null : FINDINGS.panel.end),
      filings: () => (LIVE.filings ? null : BUILT.snap28),
      bonds: () => (LIVE.bonds ? null : SNAP17.bonds.curve_meta.as_of),
      credit: () => SNAPPC.credit.asof,
      digest: () => SNAP24.digest.built,
      nowcast: () => SNAP27.nowcast.data_through,
      futures: () => SNAP29.futures.runs.pysystemtrade.built,
      labs: () => (LIVE.labs ? null : SNAP14.labs.trend.now.date),
      analysis: () => (LIVE.technicals && LIVE.statements ? null : SNAP16.technicals.as_of),
      ml: () => (LIVE.ml ? null : SNAP15.ml.today.notes.date),
      deeprl: () => SNAP38.deeprl.data.to,
      reality: () => (LIVE.reality ? null : SNAP15.reality.checks.correlation.now.month),
      edge: () => BUILT.snap15,
      levers: () => LEVERS_DATA.asof,
      portfolio: () => (LIVE.portfolio ? null : SNAP20.portfolio.end),
      geometry: () => (LIVE.geometry ? null : SNAP22.geometry.notes.end),
      matrix: () => BUILT.snap21,
      mind: () => BUILT.snap14,
      code: () => BUILT.snap14,
      edges: () => SNAP26.discovery.universe.panel.to,
      reasoning: () => SNAP25.reason.panel.to,
      methods: () => SNAP25.crossfield.end,
      crossfield: () => SNAP25.crossfield.end,
    });
    // v0.61: two desks are part published file and part snapshot, and say which part is which
    const day = (s) => isoNice(String(s).slice(0, 10));
    Object.assign(SNAP_NOTE, {
      bonds: () => {
        if (!LIVE.bonds) return null;
        const b = SNAP17.bonds, ds = Object.values(b.facts || {}).map((f) => f && f.duration_as_of).filter((s) => typeof s === "string" && /^\d{4}-\d\d-\d\d$/.test(s)).sort();
        return `Curve and fund prices of ${day(b.curve_meta.as_of)}${ds.length ? ` · fund durations as their sponsors reported them, ${day(ds[0])} to ${day(ds[ds.length - 1])}` : ""}`;
      },
      futures: () => {
        const r = SNAP29.futures.runs;
        return LIVE.futures && r.databento && r.pysystemtrade ? `Long record: snapshot of ${day(r.pysystemtrade.built)} · Databento record: run of ${day(r.databento.built)}, refreshed weekly` : null;
      },
    });
  })();
