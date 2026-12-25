# Changelog

Release notes, newest first. The page's Appendix desk carries the same history with dates; the failure log
(Memos desk) carries every number that turned out wrong.

Version 0.61: two desks the runs already write for, and showed old snapshots.

- **Futures.** The weekly run on GitHub writes the Databento record (2010 to now, with hedgers' positions). The desk
  was built to show it beside the long record and never received it, so a public page said "Pending: needs your
  DATABENTO_API_KEY, on your computer or in GitHub". The library now loads the weekly file, checks its shape against
  the long record's, and shows it: the live table, the book as of its last month, and the date of the run. A file
  it cannot read leaves the long record alone.
- **Bonds.** The daily file carried the day's Treasury curve and fund prices collected by hand in October. The desk
  could not use it, because it reprices each fund from its price today and would have answered "TLT goes from $81
  to ..." about a fund no longer at $81; it stayed on an October snapshot. The run now takes each fund's newest
  close (`bondlab.live_prices`, Yahoo then Stooq; a quote half or double the reported price is refused), and the
  desk takes the file only when every priced fund's close is within a week of the curve. Fund durations are still
  the sponsors' reported figures and the label says from when. The desk changes on the first daily run after this
  release; until then it keeps its snapshot.
- **Labels for a desk that is part file, part snapshot.** "Long record: snapshot of Oct 27, 2026 · Databento
  record: run of Dec 19, 2026, refreshed weekly" on Futures; "Curve and fund prices of <day> · fund durations as
  their sponsors reported them, <from> to <to>" on Bonds.
- **Folding.** A desk in the daily group opened by its own link was folded while still empty and marked done, so it
  stayed fully open where the same desk reached from another was folded. It is folded once it is drawn.

Version 0.60: the two months that fell back, and a VIX futures record that reaches the present.

Two items from the list v0.59 left open. Both change published figures on the next daily run, and both say so.

- **January and February 2018 are sized by the live rule.** Since v0.40 the page has said that two early months
  "fell back to the simple limits". The cause was never found until now: the one-day VaR backtest, a report that
  sizes nothing, divided by zero when the book had under about 310 days of history (its filtered model needs 250
  days for a first quantile and skips 60 more), and the error took the month's sizing down with it. The report now
  says there is too little history to test. The record's first two months move, so the daily run computes the
  record before and after once, on the same prices and yields (`site/data/restatement_v060.json`), and the Track
  record states the revision from that file. Nothing is restated by hand, and no figure here was computed on
  stand-in data: the fault was located on the mirror's real prices with stand-in yields, and the numbers come from
  the run.
- **The crash-cover test no longer stops in March 2024.** The public futures record (pysystemtrade) ends there.
  From its last day the record is continued from Cboe's own per-contract settlement files, following the contracts
  two, three and four calendar months ahead, with every contract's own settles kept so an open option is marked on
  its own future. It is all or nothing: every contract month must be read, each file must carry its own contract's
  label, the newest settle must be recent, and where Cboe and the record price the same contract on the same day
  they must agree (median gap 0.20 VIX points, 90th percentile 0.75). Otherwise the test runs on the shorter record
  and the page says where it ends. File names follow Cboe's holiday rule (the Tuesday when the usual Wednesday or
  the options' Friday is a holiday: June 2024, March 2025, May 2026). The file layout and that rule were checked
  against Cboe's live files before release; the continuation itself first runs on GitHub, where the host is
  reachable, and its first figures will be read there.
- **One more tested fall.** "2024: the August unwind" (July 10 to August 7, 2024, the Nasdaq-100 fund's closing high
  to its closing low) joins the list, now that the futures reach it.
- **Status report.** Two new warnings: a month of the walk-forward that fell back, with its error, and a futures
  record that could not be continued, with the reason.

Version 0.59: the second false failure, and the pages brought in line with the hedge order.

A read of the repository and the site as a visitor would meet them: the README, the Actions tab, the first screen.

- **The daily run was still marked failed, falsely, on Dec 23 and Dec 24.** v0.58 removed one false failure and
  its notes said the alert would close. It did not. A second status check, "Every file comes from the same run
  day", compared calendar dates in UTC. The run that sets the call starts after the US close, about 23:45 UTC, and
  takes an hour, so it began on one date and ended on the next; the check failed it with every file written
  inside the same hour. The check now measures the hours between the oldest and newest file against the longest a
  run may take (`status.RUN_SPAN_HOURS`, six; the job's own limit is four) and is named "Every file comes from the
  same run". The calls and published figures were right throughout; the run's red mark, the open "Daily run
  failed" issue and the line "1 failing" on Today's call were not. The run of Dec 24 started early, finished at
  23:54 UTC and passed; that was the clock, not a fix.
- **Today's call said bonds return as the hedge when they move opposite to stocks.** v0.56 took Treasuries out of
  the call and that sentence stayed, on the summary and in the library, as did the engine desk's "Min-variance TLT
  ratio when the regime allows it", the memo's fourth step and the README's third. All five now say what the engine
  does: crash cover and Treasuries are tested beside the call and stay out of it until their own tests earn them a
  place.
- **The summary's Today's call still printed "prices through" at its top.** Home and the status line lost the date
  on Dec 13 and this line was missed. The library keeps its fuller line, and each decision still names the session
  it was sized on.
- **The notice for an old copy said "Check the run log".** No page shows a run log. It now says to treat the call
  as out of date.
- **README.** Status badges for the tests and the daily run, a short section on how the engine, the pipeline, the
  site and the tests are built, and counts brought up to date, still inside one page. A `.gitattributes` file marks
  the two assembled pages and the data snapshots as generated, so GitHub labels the repository by its hand-written
  code (Python) and not by 16 MB of assembled HTML.
- **Tear sheet.** "Nine-name" and "0.49x average exposure" replaced by the summary's plain words.

Version 0.58: a run that failed with nothing wrong, and desks that did not show what they said.

A pass over everything the daily run has published since v0.55, looking for recorded errors. It found two faults
that v0.55 introduced and closed most of what that version left open.

- **The daily run was marked failed from Dec 15 to Dec 22, falsely.** One status check, "Every file was rewritten
  by this run", reads the time of the checkout from files no step writes. README.md was on that list, and v0.55
  made the memo step rewrite the README's results table. On any day the table moved, the README became the newest
  file in the run and all fourteen tracked files read as "kept from an earlier run". The calls, the ledger and the
  figures were right and were committed every day; the run's red mark and its alert were not. `status.CHECKOUT_REFS`
  now holds only files the run never writes, and a test reads the workflow's commit step to keep it so.
- **A direct link to a daily desk showed old figures without their label.** The five desks wired in v0.55 draw
  once, so they wait for their file. The wait was installed after the first view had been drawn: a page opened
  straight on Labs, Machine learning, Portfolio or Geometry drew the snapshot, and when the file arrived the
  "Snapshot of" label came off while the August or September figures stayed. The wait is now in place before
  anything is drawn. The tests open each desk by direct link with its file arriving late and check the figures.
- **Technicals and Statements read their daily files.** The snapshot's technicals were oil, gas and the VIX as of
  Oct 27, on a desk whose own tile says "every holding in the daily run". Field by field, the daily files hold
  everything the snapshot's entries hold and more; they now replace it when every asset and company passes that
  comparison. The desk's selectors were also added twice when its sources table arrived; they are rebuilt instead.
- **The daily Reality check gets its two missing inputs.** The command passed neither the newest stock-bond
  correlation nor the series for the correlations in stocks' worst months, so its file lacked both and the desk
  could not use it. It now reads them from the same run's research.json and brain.json (`cli.reality_inputs`). The
  desk takes the file once it is whole, which is from the next run.
- **The Bonds desk no longer calls October 22 "today".** Its case study is labelled as one day's tape.
- **A missing figure carries no sign.** The Decide desk printed "CRWV +n/a" for a debt-growth figure the filings do
  not give. Found by a crawl of all 71 views with and without the day's files, which reported no page errors.

Not fixed, and labelled on the page: Bonds keeps its snapshot. Its daily file carries the day's Treasury curve but
fund prices from October, and a desk that reprices funds from their prices must not mix the two.

Also read in this pass and left alone: two early months of the walk-forward use the simple limits (disclosed on
Track record); four feed sources fail or are skipped out of twenty-four (reported in the status); the Databento
adjustment-factor request is refused by the plan (reported).

Version 0.57: the crash cover, beside traded prices.

v0.56 tested the cover with modelled option prices and kept it out of the call for that reason. This version adds
the nearest thing to it that has a traded-price record.

- **Two Cboe indices, read by the daily run.** VXTH holds the S&P 500 and buys one-month VIX calls each month at the
  ask. PPUT holds the S&P 500 and buys a one-month put struck 5% under the index at its traded average price. Cboe
  computes both from the options that traded. Each index less the S&P 500 with dividends is what the cover added
  (`cover.traded`, `pair_stats`; `track.json` `cover.traded`).
- **What is compared with the model.** Each named fall, the cost of a typical year (the median calendar year of the
  difference), and how many typical years of cost the 2020 crash paid back. The last does not depend on the size of
  the budget, so it can be set beside the model's own figure. The page also counts the falls in which the model and
  the traded index point the same way.
- **What it does not test.** The indices use one-month options, larger budgets and the S&P 500; the sleeve uses two-
  to-four-month options, 1% a year and the Nasdaq-100. They test the idea and the model's pattern. The sleeve's own
  prices are still modelled, and it stays out of the sized call.
- **Nobody reads these figures before they are published, so the checks refuse.** A Cboe file must open with
  `DATE,<NAME>`, start on its base date at 100, hold its whole history in order with no gaps in format and no
  one-day move over 30%. The base must return what the S&P 500 with dividends returned in 2008 (-37.0%) and in 2013
  (+32.4%); the price index, which leaves the dividends out, fails both. Any failure publishes no traded block, and
  the page says the comparison could not be read. It is never drawn in part.
- **The base** comes from the first source that answers: the S&P 500 Total Return index, then SPY with its
  dividends put back.

Not exercised here: this session cannot reach Cboe or the base's sources, so the first real figures are the daily
run's. The file format was confirmed by reading both files through a web reader.

Version 0.56: the hedge, restated in the order the book relies on it.

The call named two hedges, the index short and a bond leg, and tested a third (the VIX) only in a release snapshot.
The bond leg's own test never supported its place in the headline. This version puts the three in order and says
what each test found.

- **The Nasdaq-100 short is the hedge in the call, and the only one.** On the book's own days a short at the book's
  beta removed 90% of the variance and held the worst loss to 24% (47% unhedged). It costs the index's return and
  leaves the part of a loss that is specific to the nine stocks. Nothing about its sizing changes.
- **Treasuries left the call's words.** Held only when their correlation said they hedged, long 20-year Treasuries
  removed 3% of the book's variance; the worst loss was 50% against 47% unhedged, and 2022 was worse with them. The
  bond leg was named in every call since Nov 4 and was never counted in the record or held in the paper account, so
  no published figure moves. The ledger still logs the reading with every entry (`bond_hedge`, `bond_state`,
  `bond_ratio`), now with `bond_in_call: false`. It returns to the call if it starts removing risk on the book's days.
- **Crash cover is new, and is not in the call** (`buildout/cover.py`). A fixed 1% of NAV a year, a twelfth each
  month, on options bought about four months from expiry and sold at about two: calls on the VIX struck 50% over
  the future, or puts on the Nasdaq-100 struck 20% under the index. The premium is the most the sleeve can lose. The
  record step runs it every day beside the rule's record and the book held in full (`track.json` `cover`).
- **What the model says the budget bought.** A typical year costs 0.8% of NAV. In the 2020 crash the calls were worth
  3.4% of NAV at the low (2.2% to 6.7% across the three volatility assumptions) and the puts 1.5%; sold on schedule
  instead of at the low, the calls kept 0.8% for the year. In 2022 neither paid. Eight purchases in ten lost most of
  their premium. It covers a fast crash and little else; a slow fall is the index short's job.
- **The option prices are modelled, and the page says so wherever a figure appears.** The VIX futures are real
  (pysystemtrade's record, Feb 2006 to Mar 2024), as are the index and the VIX. Black-76 at an assumed volatility of
  0.7, 0.9 and 1.1; Black-Scholes at the VIX times 1.25 plus a skew; a 10% round trip on premium. The first draft
  priced the calls off the future's realized volatility, which made a far call nearly free in a calm year and the
  March 2020 payoff 500 times its cost; it was replaced before anything was published. The sleeve stays out of the
  sized call until it is tested on traded option prices, which the current data plan does not carry.
- **Book risk shows the three in order** ("Three hedges, in the order the book relies on them"), on the summary and
  the library, with the named falls beside the sleeve and its effect on the rule's record once the daily run has
  written it. Home, Today's call, the memo and the tear sheet no longer state a bond hedge with the call.

Version 0.55: old figures no longer pass as current ones.

An audit for stale data, run by crawling all 73 views of both pages twice: once with the day's files and once with
them blocked. The published summary was current. Three other places were not, and each stated its figures in the
same voice as a current one.

- **A copy without the day's files said "prices through Nov 5".** Both pages carry a snapshot from the last full
  release so they still open when the daily files cannot be loaded (a preview, a saved copy). Nothing on the page
  said which it was showing. Now a notice across the top of every view says the page is on its built-in snapshot,
  gives the snapshot's date, and says it is not today's call (`staleNotice` in boot.js). The Home line that named a
  "superseded" decision from the same snapshot is not shown in that case.
- **A page with old files says so too.** If the newest prices on the page are more than three business days old
  (the mandate's own limit on a call's data), the same notice says how old and points to the run log. It replaces a
  line that only the Home view carried.
- **Five library desks read their daily files.** The run writes twelve files the pages never read. Five of them match
  what their desks draw from: Labs and Machine learning (data through Sep 2026, now Dec 2026), Portfolio and Geometry
  (Aug 2026, now Nov 2026), and the RL panel. Each file is checked against the snapshot's shape and the desk's own
  test before it replaces the snapshot; a file that fails keeps the snapshot and its dated label, and is listed under
  the page's problems (`takeDaily`, `sameShape`).
- **The README's results table is generated.** It was typed by hand on Nov 20 from the Nov 19 run, one run before
  v0.48's accounting restated the index-short record. It gave that version +17.2% a year and a Sharpe ratio of 0.93;
  the published record has said about +15.5% and 0.88 since Nov 21. `scripts/memo.py` now writes the table between two
  markers from the day's files, `--check` fails if it drifts, and the daily run commits it.

- **The memo says a clean pass as one.** The first run to publish the daily-cadence record (Dec 12, under v0.54)
  wrote "realized volatility was over 20% in none of one-year windows". It now reads "stayed inside 20% in every
  one-year window". Two tests that assumed a record without that test were failing on the published data and are
  fixed: one pinned the memo at under 140 lines (it is 142), one checked the v0.52 wording against a record that now
  takes the v0.53 branch.

- **The summary no longer prints "Prices through" at its top** (Dec 13). The page is rebuilt every day, so the date
  read as a caveat on a current page; the notice above is what speaks when the page is not current. Home's top line
  and the status line on Today's call drop it. Each decision still names the session it was sized on, the library
  keeps its fuller line, and the placeholder "Data through Oct 23, 2026" that sat in the markup is gone.

- **The name left the top and the footer is two links** (Dec 13). Home's top line is gone from the summary. The
  site footer keeps "Source code" and "LinkedIn" and drops the line beside them (name, version tag, one-line
  disclaimer). Home's opening paragraph drops "A model book: not personal positions, not investment advice." The
  headline still says "model portfolio", the version is still in the changelog on How it works, and the memo and
  the library keep their own lines. On a narrow screen the two links sit clear of the desk bar.

That same run was the first under v0.54 and did what v0.54 was written for: the mirror's Dec 11 row had been written
before the close, the run dropped it, pulled the Dec 11 closes directly, and logged entry 24 on the whole session.

Not fixed, and said so on the page:

- Four desks (Technicals, Statements, Bonds, Reality check) have daily files whose format no longer matches what the
  desk reads. They keep their snapshot under its dated "not refreshed daily" label. Reading them means reworking the
  desks.
- The research desks built from one-off studies keep their dated labels. The snapshot built into the page is still
  the Nov 5 one; it is now labelled wherever it shows.

Version 0.54: the call no longer waits on two clocks it does not control.

v0.52 fixed one failure and caused another. It made the run wait until the price mirror had published a whole
session, and scheduled four starts a day on the assumption that a start which came too early would be followed by
another. GitHub started the job once in the day and a half after the release (run 39, Dec 11, twelve seconds),
before the mirror's rebuild that day; the gate skipped it, and no call was logged on the Dec 10 close. The site had
a second, older fault: its workflow uploaded the pages and deployed them in one job, seconds apart, and the deploy
step sometimes asked for the upload before GitHub had indexed it ("No artifacts named github-pages were found").
That failed 15 of the workflow's first 65 runs, the v0.52 push among them, so the public site kept serving the
files of the run before v0.52.

- **The call is sized on the newest closed session by the clock** (`book.last_closed`, `freshness.last_closed`):
  the last session whose close, plus half an hour, has passed. Before, it was "the session before today in New
  York", so a run after the bell sized on yesterday.
- **Rows the mirror wrote before their session closed are dropped** (`book.whole_sessions`), by the mirror's commit
  time, or by volume when that cannot be read. v0.52 stopped and waited on such a row; now it is removed and the
  pull continues from the last whole session.
- **Closed sessions the mirror does not hold yet are asked for directly** (`book.direct_fill`; Yahoo, the mirror's
  own origin, then Stooq, through the fetcher the cross-check has used since v0.47). A row is appended to every
  file, or to none, and only if the direct closes match the mirror's on its last sessions (at least three, within
  1%). Appended rows carry the close only: no dividend until the mirror publishes the session. The rows are kept
  with the day's cache so the book, the record and the marks of one run are priced alike.
- **One session short is a warning; two stops the step.** If the direct pull does not answer, the book step tries
  again for up to half an hour, then sizes on the newest whole session it has and says so in `book.json` and
  `status.json`. It never sizes on the row the mirror wrote mid-session: a test runs forty combinations of start
  time, mirror write time and direct-source availability against the files as they stood on Dec 9.
- **The gate runs the job whenever the newest closed session has no call** (`freshness.decide`). It no longer asks
  whether the mirror has published.
- **Pages builds and deploys in two jobs**, as GitHub's own workflow does, and tries the deploy a second time after
  a pause if the first fails.
- `status.json` gains two warnings: whether the call is on the newest closed session, and whether its newest closes
  came from the mirror or from a direct pull.
- The direct pull could not be exercised from the session that wrote this (no route to Yahoo or Stooq); it is
  tested against stand-ins, and the fetcher itself has run in the daily job's cross-check since v0.47. The first
  run on GitHub is its real test; `site/data/run_log.json` and `book.json` `validation.fill_tried` will say what
  happened.
- No size, limit or cost changed.

Version 0.53: the rule sized at every close, which is how the live call is made.

v0.52 left a question open in the memo itself. On the record, realized volatility was over its 20% limit in 11% of
one-year windows, past the memo's line for rework, and the record could not say whether that was the rule or the
record: it sets the size once a month, and the live call sets it every day.

- **The daily-cadence record** (`track.daily_rule_path`, policy `call_daily`, `track.json` under `cadence`). The same
  rule is sized on the data to every close and held the next session, on the same days and with the same costs as
  the monthly record. A day the rule cannot size holds the monthly size and is counted.
- **`book.size_only`**: the size, the binding limit and the four sizes, and nothing else `build()` computes. It and
  `build()` call one shared function, so they cannot drift apart; a test holds them equal to the last digit. About
  a second a close instead of seven.
- **`evaluate.cadence`** reports both versions side by side: the three limits out of sample, return, Sharpe ratio,
  trading and cost, and the daily version less the monthly one with bootstrap intervals. It applies the memo's line
  to the daily version, which is the rule as it is run. If the limit is still exceeded it also states how much
  smaller every size would have had to be, labelled as read off the sample after the fact.
- **The Track record and the memo state the result** in a new section, "Does it hold when the rule is sized every
  day?", and the memo's rework bullet now answers with the daily version. The headline record stays the monthly
  one for now.
- **A check made while writing this**, on the mirror's prices through Dec 4 with stand-in yields (the session
  could not reach the Treasury or FRED, so these are not published figures): sized monthly, volatility was over 20%
  in 5% of one-year windows, at worst 21.1%, all of them windows ending between March and September 2020; sized
  daily, in none, at worst 19.0%. Return 14.7% a year against 15.1% (difference inside its interval), Sharpe ratio
  0.78 against 0.78, trading 2.1 against 2.3 times NAV a year. The first run on GitHub computes the real figures.
- **The volatility recursion is twice as fast and the same to the last bit** (`book.ewma_vol` read each return
  through pandas). `build()` returns byte-identical output on four reference dates.
- The record step's limit is 55 minutes (was 25). The daily path has its own 20-minute budget; past it, the path is
  left out and the record says how far it got.
- No size, limit or cost changed.

Version 0.52: completed sessions only, and a call when the data is there.

Two failures with one cause. The price mirror the call reads is rebuilt once a day at a time that moves: between
10:30 and 12:20 UTC through Nov 21, 2026, then later each day, and at 13:58, 14:46 and 17:10 UTC on Dec 7, 8 and 9.
The last two fell inside the New York session, so the mirror's newest row was part of a session labelled as that
day's close.

- **Dec 8: no call.** The run that started at 22:26 UTC stopped at the book step (status.json: book.json kept from
  an earlier run). Its log could not be read from the session that wrote this release; the mirror's commit times
  are public and are what this account rests on.
- **Dec 10, 01:48 UTC: a call on part of a session.** The run asked a second source to confirm the Dec 9 row, got
  no answer, and sized on it. Ledger entry 22 says the Dec 9 close and is less than three hours of that session.
  Entries 1 to 21 were checked against the mirror's commit times: each was sized on a whole session.

What changed:

- **Rows for a session still trading are dropped** (`book.completed_only`) before validation, sizing, the record or
  the cross-check read them. Replayed against the mirror as it stood, the Dec 8 run sizes on the Dec 7 close.
- **The newest row must be a whole session** (`book.publication`). Decisive evidence is the time of the mirror's
  last commit to its price file (`buildout/freshness.py`): before that session's close plus half an hour, the row
  is part of a session and the run waits for the next rebuild. When GitHub's API does not answer, volume stands
  in: across the names, a newest bar on less than 45% of its usual volume is part of a session (no whole session
  in ten years of the mirror's history was under 50%; early closes use 22%). The Dec 9 row carried 36%.
- **Entry 22 stays in the ledger and is flagged** (`ledger.PARTIAL_SESSION`, `live.json` under `flagged`). The next
  run computes what the same engine gives on the whole Dec 9 session and the Track record and the memo state both.
  Its size is within a rounding of the call before it; it also turned the bond hedge on for the first time in the
  live record, on a partial day. The gate does not count it as the Dec 9 call until a run has looked at the whole
  session, so the published files are rebuilt on the whole of Dec 9 as soon as the mirror has it.
- **The job starts four times a day and a gate decides** (`scripts/gate.py`, standard library, a few seconds). The
  full run happens when the mirror has published a session the ledger has no call on, when a call is 26 hours
  overdue (so the alert opens), or by hand. GitHub starts scheduled jobs hours late and the mirror's rebuild time
  moves; one fixed start a day missed sessions for both reasons.
- **A failed command says why, in the repository** (`scripts/step.py`). The call's commands run through a wrapper
  that writes a failure's last line to `site/data/run_log.json` with credentials removed; `status.json` repeats it
  as a failed check and the alert issue carries it.
- **The closes with no call are counted** (`live.json`, `coverage`): 21 of the 26 closes from Nov 3 to Dec 9 have
  an entry; Nov 30, Dec 1, Dec 2, Dec 7 and Dec 8 do not. The Track record, Home and the memo state the count. On
  a missed close the call before it stays in force and is marked as usual.

The first real evaluation (v0.51) arrived with the same run, and the memo applies its own test to it:

- **The volatility limit is due for rework by the memo's test.** Realized volatility was over 20% in 11% of
  one-year windows, at worst 21.4%; the memo's line for rework is one window in twenty. The memo and the Track
  record now say so, say that the record sizes monthly while the live call sizes daily (so the record cannot show
  whether the daily call would have stayed inside), and say the limit should be read as a target overshot by up to
  7% until that is tested. `evaluate.calibration` lists the stretches of windows over the limit, so the next run
  says when.
- **The bond hedge is stated as a position.** When it is on, the call and the memo say what it is: long 20-year
  Treasuries worth the logged ratio of the stock position.
- The failure log's Dec 4 entry said no call was made for the closes of Nov 30 through Dec 3. The ledger has an
  entry on the Dec 3 close; the entry now says Nov 30, Dec 1 and Dec 2.
- No size, limit or cost changed. The record's arithmetic is as it was.

Version 0.51: the evaluation an investment committee asks for, and cash as the 3-month bill.

- **What the rule adds** (`buildout/evaluate.py`, in `track.json` under `evaluation`). The rule is compared with a
  constant share of the book at its own average exposure, the rest in cash, so the part of the gap to holding in
  full that is only "held less" drops out. Differences in return and Sharpe ratio carry 95% intervals from a
  stationary bootstrap of paired days (2,000 resamples, mean run 21 days, fixed seed), and the page says whether
  each is distinguishable from zero. The worst loss is one path, so it gets no interval; the page says instead
  whether the difference survives resampling the same days in another order. The size at each month-end is
  correlated with the next month's return and volatility.
- **Did the limits hold.** Realized volatility in every one-year window, the realized average of the worst 5% of
  21-day returns, and the worst fall in every one-year window, each beside its limit and judged as the limit is
  defined, with the share of each limit used at the worst.
- **Cash is the 3-month Treasury bill** (`DGS3MO`). The 2-year yield stood in for it, a shortcut the limitations
  listed. A yields file cached before this release is read again in full; if the bill is missing the 2-year yield
  is used and the book's warnings say so. Every Sharpe ratio and cash leg moves a little: the daily run computes
  the record before and after once, on the same prices and yields (`site/data/restatement_v051.json`), and the
  Track record states the revision from it.
- **What would hurt** (Book risk, on the summary): the stated scenarios and the past episodes at full size, at the
  call's size, and at full size with the index short.
- **Investment memo** (`docs/MEMO.md`, `scripts/memo.py`): recommendation, what the rule is, the book, the
  evidence, what would hurt, what would change the call, limitations. Written from `site/data` and the ledger by
  each daily run, so it carries the site's numbers. Linked first in the README and from Home.
- Nothing here feeds the call except the cash series. No limit moved.
- Tests: `tests/test_v51.py`; `tests/test_yields_second_source.py` covers the bill series.

Version 0.50: a plainer site, and a second source for the call's yields.

- **The call had stopped.** From Dec 2 the Treasury's site refused the daily run; the cached yields went more than
  three sessions stale and the run refused to size, so the newest call stayed at the Nov 27 close. `book.treasury()`
  now reads DGS2, DGS10 and DGS20 from FRED when home.treasury.gov does not answer (the same numbers, republished),
  merges them after what the Treasury printed, and reports the source in the book's warnings. In the failure log.
- **Header.** One bar: the name, text links, a search button. No mark, no version tag, no capsule, no pills, no
  shadows or lift on hover. The library's sub-menu is a row of text links. On a phone one Menu button opens the list.
- **No switch for the formulas.** The summary leaves them out; the library shows them. The M shortcut is gone.
- **Buttons** are one height and one radius. **One footer** carries the disclaimer, the version and the links; the
  per-page disclaimers and the home page's signature block are gone from the summary.
- **More useful.** Today's call lists the last eight calls and how each changed. Book risk opens with the nine
  holdings: weight, share of the book's risk, beta to the Nasdaq-100. The status line counts failing checks instead
  of listing them.
- **Plain names.** Home's headline says what the site is. Twenty-three library desks are renamed (Swans to Tail
  risk, The brain to Shock transmission, Card room to Decision theory, Legends to Investor frameworks, and so on);
  links and addresses are unchanged. "Workshop" is "Theory and background". Search says "Search the site".
- Tests: `tests/test_v50.py`, `tests/test_yields_second_source.py`.

Version 0.49: the brief. The front page is cut to five pages for a reader who knows finance and has ten minutes. No
number, rule, call or ledger entry changed, and nothing was deleted: the library carries every desk as before.

- **Five pages, one menu row.** Home, Today's call, Book risk, Track record, How it works. The other ten desks that
  carried the call (Decision engine, Hedge test, Execution, Inventory, Memos, Fundamentals, Parameters, Data lineage,
  Architecture, Appendix) are in the library under the four groups they always had, and a link to one opens it there.
- **Each page is its first screen.** The sections the brief keeps are named in `site/src/boot.js` (`BRIEF_KEEP`);
  the rest is hidden on the front page and shown in the library. About 2,700 words on screen where the fifteen
  desks ran to about 62,000. Each page ends with one line of links to the full desk and the two a reader is most
  likely to want next.
- **Plain words.** "53% of full size", not "0.53x of the book". "Loss in a bad year", not "one-year drawdown, 95th
  percentile". "Simulation", with "walk-forward" given once. The short wording is written by the same modules from
  the same data as the library's (`BUILD_CORE` branches in `today7.js`, `landing.js`, `book.js`, `trackdesk.js`),
  so the two pages cannot disagree on a number. The formulas are hidden on the brief until asked for.
- **Today's call** is the call, three steps, why not bonds, what would change it, and the three limits in one card.
  **Book risk** is the three limits and the menu, seven columns. **Track record** is the three records, four rows of
  the simulation against holding and the Nasdaq-100, and the hindsight caveat. **Home** leads with the worst loss,
  then what it cost.
- **How it works is new on the brief.** The old page explained the forecasting model, which today has no say in the
  call (its gate is at 0%). The brief's page is the six steps that make the call: measure the risk, apply the
  limits, offer the hedged alternative, hedge with bonds only when bonds hedge, let a forecast move the size only if
  it has earned it, record the call first. Then eight terms and what this is not. The old page is in the library.
- **README** cut from 134 lines to 67; what it carried is in `docs/REFERENCE.md`, unchanged.
- Tests: `tests/test_v49.py`. `tests/test_v43.py` and `tests/test_v45.py` pinned the fifteen-desk front page and
  that a desk reads the same on both pages; they now pin the five desks and that the library still carries all
  sixty-six views.

Version 0.48: accounting, fills and limits. Release 1 of the second outside audit's implementation plan (E01 to
E05), first built on v0.46 and merged onto v0.47. Each finding was reproduced with an offline fixture, fixed, and
pinned with hand-calculated tests. The call is unchanged and no ledger entry was rewritten.

- **E01, accounting (`buildout/nav.py`).** One order of events: positions and cash, marks, desired dollars, net
  trades per instrument, costs once, ending NAV. Turnover is two-way over the pre-trade NAV; targets are weights of
  the pre-cost NAV. `track.max_drawdown` (v0.47's starting-value convention) now calls `nav.max_drawdown`. The
  walk-forward and the live record net the sleeve's size change and the trades inside it per name
  (`nav.sleeve_turnover`); they were charged as two sums.
- **E02, fills (`execution.record_fills`).** Identity is the execution, not the order. An order's total so far
  (`cumulative=true`) adds only what is new and may not fall. Quantity and price finite and above zero; a refused
  row is kept under `rejected` and changes nothing. Excess, a stranger to the ticket and a price through the limit
  are recorded and flagged. A repeat appends nothing. `execution.replay` rebuilds the account from the log,
  v0.47's corrections included. `FILL_ADAPTERS` states what each route sends.
- **E03, paper settlement (`PaperBroker.settle`).** Sessions resolved first, fills taken in session order (sells
  before buys inside one close, then time written, then id). Settling late equals settling after each session.
- **E04, constraints (`buildout/limits.py`).** One evaluator: metric, value, limit, headroom, units, pass / fail /
  unchecked; compliant means every required check passed. The 1.50x long cap and the 2.00x limit on long plus short
  (`max_total_gross`, in `config.py` since the hedge policy) are both checked by name in the menu, the recheck and
  at publication. No limit was added or moved. The record's hedged row holds the menu's high end as the ledger logs
  it, so in months where full size needed a short above 100% of NAV it holds the largest row inside 2.00x.
- **E05, mandate.** `execution.plan(limits=...)` plans under the tighter of the planner's and the mandate's limits
  (`limits.tighter`), so v0.47's whole-book rebalance aims at a target the mandate allows. Gross and cash are
  checked on the projected account (`limits.project`); buys a fee or rounding would push past a limit are cut to
  fit; an account in breach rebalances and may only be repaired. `mandate.authorize` reads the account as it is
  now. `trader.stale` replans a staged ticket when the holdings, cash or a quote (50 bp) have moved, beside v0.47's
  check that it was planned on the call in force.
- **Restatement.** The before and after of the record need the raw prices and the Treasury file, which live only in
  the daily run's cache. The next daily run computes them once on the same inputs (`scripts/restate.py`, base
  1c8e926) and commits `site/data/restatement.json`; the Track record desk states the revision from it.
- Tests: `tests/test_accounting_invariants.py`, `tests/test_execution_events.py`,
  `tests/test_policy_constraints.py`, `tests/test_v48.py`. One v0.42 test relied on the assistant broker reusing a
  ticket the paper broker had planned; it now plans its own.
- Print: Home's call board no longer splits across a page break (its cards printed over the next page's text).

Version 0.47: an audit of everything, and what it changed. Four independent reviews (the math that sets the call;
the ledger, the marked record and the paper bot; the data pipeline and the workflows; every number the pages and the
README state) were run against the code and the published files, each finding reproduced before it was fixed.
**The call is unchanged**: on the same prices the engine returns 0.533066x with the drawdown cap binding, before
and after. **The walk-forward record is unchanged**: rebuilt through Nov 17 on the fixed code, every policy matches
to four decimals (the call's Sharpe 0.78, worst drawdown 23%). What did change is listed here, with its size.

The record:

- **A call is marked from the first close after it was written.** The ledger stamped the effective date from the
  UTC calendar day, so a call written on a Saturday (or after the close) was marked from Friday's close, a price
  that came before it. Two of twelve entries (5 and 10) were affected. New entries store the causal date; old
  lines are never edited, so `ledger.governs_from` puts each in force where its write time allows and `live.json`
  lists the two that moved (`restated`). The live record: -2.4136% restated to -2.4084% (half a basis point).
- **The chain is anchored outside the repository.** `verify` detects an edit that was not rehashed; it could not
  show that the whole chain had not been rewritten, since whoever can push can rehash. The daily run now signs the
  SHA-256 of `ledger/calls.jsonl` and writes it to Sigstore's public transparency log (`gh attestation verify
  ledger/calls.jsonl --repo jamesplacco/buildout`). `verify` also checks that data dates advance, that no entry is
  stamped in the future and that every effective date is a session, and `live` refuses to overwrite a `live.json`
  whose ledger head is no longer in the chain. The docstring says what the chain proves and what it does not.
- **The paper account's first fill is corrected, in dollars.** Its only fill (Nov 11) was priced at the Nov 10
  close, a price older than the order. Nothing chained is rewritten: the next pass appends a correction record that
  debits $379.90 (equity $98,262.56 to $97,882.66, -1.74% to -2.12%), and `paper.json` carries it.
- **The paper bot follows the call.** Its only trigger was a 2%-of-equity band per name, so the largest name needed
  the size to move about 0.14x before anything traded: any call from 0.36x to 0.62x produced no order. It now also
  rebalances when the whole book is more than 1% of equity from the call, and plans on the call that governs the
  session the fill is held through, as `live.json` does. The evidence gate counts exchange sessions closed with a
  position after a fill made under that rule (0 today, not 6 pass dates).
- **The bond-hedge flag reads today's regime.** It was "on" only if a nine-year statistic crossed a line; it now
  follows the book's stock-bond state and logs the state and the ratio. Today: off, as before.
- **The record and the tear sheet are rebuilt every day.** Both were made by hand at each release and read Nov 5 on
  Nov 18. The daily run now writes `track.json` and `site/tearsheet.pdf`; the page reads the daily record and keeps
  the release studies (the universe checks, the deep RL sizer, the VIX study) under their own date. The tear sheet
  is redrawn: the headline figures against holding, growth on a log scale, drawdowns, the months, and the line that
  the short's 0.94 is the nine names beating the index.
- **`buildout track` ranked the universe among today's survivors.** The command downloaded the nine names of the
  book, so "chosen point in time each January" was chosen among names that are large today, and holding read a
  worst drawdown of 44%, not 52%. The published record was built from all sixteen candidates and was not affected;
  the command now pulls every candidate and a missing one is an error.

The math (none of it moves the size):

- **Scenarios had the AI shock upside down.** The "AI beyond the Nasdaq-100" move was put on semiconductors net of
  the index, a factor this book loads on negatively, so an AI sell-off raised the book. It now loads on the book's
  own return beyond the index. "AI capex digestion": -13.9% to -30.0%; "AI melt-up": +7.6% to +25.0%.
- **Hedge tables charge financing** (cash plus 100 bp on the overlay), as the backtester always did; a static 30%
  bond position's "return per year" goes from -0.2% to about -1.3%.
- **The cross-check run sized on its own past return.** `report.json`'s drawdown cap and Kelly used the book's
  in-sample mean (19% a year on names chosen in 2026) as drift; they now use cash plus 5% times beta, as the call
  does: 0.54x to about 0.50x, Kelly 0.39 to about 0.15. The old figures are kept beside them, labelled.
- **"Cash only" had a Sharpe ratio of 0.31**: rounding noise divided by rounding noise. Zero, with no PSR or DSR.
- A missing yield made the cap solver return 0.00x silently: it now raises. The size is a function of the data
  date (yields are cut at the prices' date; two runs on one day gave 0.5249 and 0.5271). Drawdowns count a fall
  from the first dollar; the plateau Sharpe is over cash; the VIX roll cost was charged at a twelfth; hedge prices
  read today's VIX and yields, not typed constants (the call spread: 1.70 points to about 4.2).

The data and the workflows:

- **Fundamentals showed balance-sheet figures up to fourteen years old** under the current quarter (Amazon's cash
  from 2017, Tesla's from 2012). Figures are read at the quarter end or shown as missing.
- **The call's prices are checked against the clock and a second source.** Staleness was measured against the
  newest date inside the pull, so a mirror frozen for a month passed. It is now the last completed session; a name
  behind the others, an unexplained move beyond a split-sized line, or a newest close more than 1% from the second
  source stops the call, and the result is published in `book.json`. The second source is Yahoo, which the mirror
  is built from, so it catches a broken copy, not a wrong original; that is stated.
- **A run can no longer publish half of two runs.** The commit step merged generated JSON on a concurrent push and
  on Nov 11 left conflict markers in `status.json`. It now places its own files whole on top of main, and commits
  nothing if another run already published a ledger line.
- **Failures are loud.** Freshness and sanity checks fail the run and reach the alert issue (one false alarm,
  a rounding tolerance, is fixed); the alert closes itself on recovery; `engine` exits non-zero when an engine
  fails; a fallback to another price source is recorded and flagged; Databento calls retry.
- **The schedule is described as it runs.** Every page said 11:17 UTC, before the open; no run has started before
  the open (GitHub starts them 5 to 9 hours late). The pages say so, and a run that does start on time waits for
  the price mirror's morning refresh.

The pages:

- The front page shows the call in force today (it showed tomorrow's as "in force" after 7 pm New York); fourteen
  links that fell back to Home resolve; the correlation label names the series it prints; figures from the
  Databento cross-check run are labelled as not the call's; desks that show a release snapshot say so and give its
  date; the README is a front door of about 150 lines, with the reference moved to `docs/REFERENCE.md`.
- Tests: `tests/test_v47_record.py`, `test_v47_math.py`, `test_v47_ops.py`, `test_v47_track.py`.

Not done, and why: the run still starts mid-session (moving it needs a scheduler other than GitHub's, or a price
source that publishes at the close); the futures workflow's fix (smaller requests, retries) has not run yet.

Version 0.46: a layout to find your way around. Where things sit changed; what they say did not. No desk was
removed, no number changed, and the call is unchanged.

- **A rail of sections beside each desk** (wide screens, 1,200 px and up): numbered as on the page, the section
  being read marked, folded sections listed under one line, in view for the whole desk. `railFor` and `railMark` in
  `site/src/guide.js`; one `<aside id="rail">` filled from the page's own headings.
- **Narrow screens:** the list under the headline is one line that opens.
- **Desk heads:** smaller headlines, less air, and the question line without its box, so the first figure is on the
  first screen.
- **Today's call:** the six readings behind the call sit beside the three steps on a wide screen.
- **Shell:** 1,320 px of content (was 1,160) for the band and the page.
- **Two node graphs** (the Brain desk's map, the Mind desk's graph) stack by their own width; beside a rail two
  columns left them narrow enough for two labels to collide, which the print run caught.
- `tests/test_v46.py` (6 tests); the stress run checks the rail against the page's headings, a folded section
  opened from the rail, and the fold at 900 px.

Version 0.45: one menu, and a library on shelves. The site had two menus that filed the same desks differently;
it now has one. No desk was removed, no number changed, and the call is unchanged.

- **One menu on both pages.** Call, Record, Evidence, Method, Library: the same five groups, names and order on the
  core page and on the full one. Before, the full page kept the v0.31 groups (Today, Evidence, Markets, Engine,
  Library), so the fifteen core desks were filed two ways.
- **The library on seven shelves.** All fifty desks outside the four groups, each filed once: markets and hedges,
  live research, studies and tests, decision tools, models and maps, engine internals, workshop. The old index
  listed 27 of the 50. The index, a library desk's sub-tabs and the map read one list (`SHELVES` in `boot.js`).
- **Names.** The desk called Desk is Today's call. The line over each headline is written from the menu.
- **Less above each desk.** The guide card is one line (the question the desk answers; when to open it and how to
  read it fold under it). A desk's contents are a numbered list, not rows of pills.
- **Home** ends with how the site is laid out, in place of the four method steps that How it works carries.
- **Phone.** The five groups fit one row at 360 px.
- `tests/test_v45.py` (6 tests); ten older tests that pinned the v0.31 groups now pin these.

Version 0.44.1: a bug hunt, reviewed. A second pass over the whole codebase found 28 defects; this release fixes
them, adds three the pass had left open, and reruns the record on the result. The call is unchanged.

- **Trading, the limits that were not limits.** The mandate's `max_gross` was never enforced (the target carried no
  total to compare). The one-day loss halt always read 0% (the pass wrote today's equity, then read it back as
  yesterday's). `trade halt` wrote `private/HALT`, which the paper bot and any run under another state root did not
  read. All three now work. No live order has ever been placed; the paper account was never near either limit.
- **Trading, the rest.** The account is valued at the quotes of the same pass. The one-ticket-a-day spacing counts
  from the session traded. A ticket handed to the assistant is marked and never handed over twice, and still takes
  its fills. A live order that times out keeps what filled. Tickets, approvals, the equity record and the paper
  account are written through a temporary file. A failed sell stops the buys on the paper route.
- **Paper fills, reconciled (added in review).** The paper account was saved before its fills reached the log. A
  pass that died between the two left an account that had traded and a log that said it had not. Every pass now
  checks first and records what is missing, once.
- **The record, rerun.** December's decision is sized on the names held from January. Hedge ratios divide by the
  same count as their covariance. The 10-year bond's duration was divided by 1 + y/2 twice. The weak-name short
  pays its trading cost. The simple limits' volatility forecast now includes the decision day's move (added in
  review). Holding, the call and the call with the short are unchanged to three decimals (0.878, 0.767, 0.926);
  five of 95 monthly decisions changed size. The simple-limits comparison moved from 0.866 to 0.855.
- **CPI timing (added in review).** The regime-switching bond hedge labelled each month with its own CPI, which
  is published two weeks into the next month. The label is now the one known at the decision. Nine of 95 months
  changed regime; the hedged book's return went from 31.8% to 32.7% a year. The look-ahead was not helping.
- **Data.** The market-data step asked Databento for dates before its dataset begins, was refused for every name
  and used Yahoo; it now starts at the dataset's first day, applies the book run's ticker-history and session
  rules, and refuses a pull estimated above $5. Yahoo's bar for a session still trading is dropped. The FRED
  stand-in from Yahoo works. A company the SEC refuses keeps its last good table, marked as carried.
- **Site.** The core page stayed blank on a link to a legend, a security or an episode (v0.43); those links now
  open the library there, and Back from the library returns to where the reader was (it had returned to the link
  that sent them, which sent them again). The buyside calculators are wired once. The paper tiles no longer show "Infinity%".
- **Engine.** The decision engine's cache had been off since v0.42.5 (the decorator sat on the wrong function).
  The MCP server answers a malformed request with an error. Weekly workflows install from `requirements.lock`.
- **Left open, by decision.** The walk-forward starts in February 2018; the regime simulation starts from today's
  state; the local cache never expires; five feeds refuse the run's requests.
- `tests/test_v44_1.py` (19 tests).

Version 0.44: how sure is the size. Two outside audits asked the same thing: the size is the leverage at which one
model's 95th-percentile drawdown reaches 25%, solved to four decimals; what does it become under other
specifications, and did the cap hold where it was used? The call is unchanged. This is how far to trust it.

- **Other models** (`buildout/sensitivity.py`, the Book risk desk). Same book, same date, 4,000 simulated years
  each. Fat-tailed shocks: 0.53x. The book's own days redrawn in runs of about a month: 0.53x. Volatility that
  moves (each day's variance follows the last day's move): a bad year at the call's size is 29% down, and the cap
  allows 0.45x. No assumed equity premium: 0.50x. The last weeks' volatility: 0.44x. The worst year's: 0.36x.
- **The draws.** Twenty seeds of the engine's own model give 0.52x to 0.54x. The third and fourth decimals of the
  published size carry no information.
- **One setting at a time.** Each limit, the premium, the tail method and the factor model's two half-lives: the
  size runs from 0.42x to 0.64x. The tail method does not move it, because the drawdown cap binds.
- **What happened** (`track.window_drawdowns`, on the six universes of v0.42.6). In 93 one-year windows of the
  walk-forward the call never fell further than the cap on the nine names (worst 23.3%). It did on the Nasdaq-100
  (11 windows in one stretch, worst 25.3%) and on the first AI theme fund (4 windows in one stretch, worst 27.1%).
  Holding at full size went past the cap in 24% to 52% of windows. Full size with the index short went past it in
  48% of windows on semiconductors. About nine years cannot confirm a 1-in-20 number.
- **Not decided.** Whether to size to the most cautious model of the shocks (0.45x) is the owner's decision. The
  engine's rule is unchanged.
- **Fix.** A link from the core page to a library desk started the library twice, the second request cancelling
  the first (the stress run caught it). It now navigates once.
- `tests/test_v44.py`; the daily `book` command now writes the block into `site/data/book.json`.

Version 0.43: the core page. "Reduce what is unnecessary." The site's front page now carries fifteen desks in four
groups (Call, Record, Evidence, Method) and the library carries all sixty-six; both are built from the same sources.

- **What a reader meets.** Four groups and fifteen desks in place of five groups and sixty-six. The Desk on the core
  page ends at what would reverse the call; how the call is derived lives under Method.
- **What the browser loads.** The core page leaves out the other desks' markup, the mind's graph (4.3 MB), the
  embedded source (2.4 MB) and every snapshot and module only the library uses.
- **How the cut is decided.** `scripts/prune_core.py` replaces a file with inert stand-ins, opens the page in a
  browser, visits and uses every core desk, and leaves the file out only if no text, table or chart mark changes and
  nothing errors. A module of code is tried only if no core module names anything it declares.
- **How the cut is held.** `tests/test_v43.py` compares every core desk on the two pages in a browser; the stress
  suite serves the site as published and follows a link from the core page into the library and back.
- **Nothing was deleted.** `site/page.html` is unchanged in content and is published as `library.html`.

Version 0.42.6 adds the universe checks (`track.universe_checks`, the Track record desk): how much of the record is
owed to a candidate list written in 2026. The same sizing rule, costs and dates are run on the candidates frozen at
the end of 2017 (14 names; Palantir and SpaceX listed later and never enter), on that list without the name whose
removal costs most (AMD), and on three funds that existed before 2018 and whose members someone else chose (QQQ, SOXX,
ROBO). Findings, through Nov 5, 2026:

- **The level is the list.** Holding the nine grew 29.7% a year; the baskets 17.3%, 24.9% and 5.2%. That gap, 5 to 24
  points a year, is selection.
- **The rule's claim holds off the list.** The call cut the worst fall on all six universes (QQQ 35% to 25%, SOXX 46%
  to 20%, ROBO 44% to 31%) and gave up Sharpe ratio on all six.
- **The short's claim does not.** Full size with the Nasdaq-100 short earned 0.93 on the nine because they beat the
  index by 8.1% a year (t 2.2). SOXX beat it by 4.6% (t 0.8) and ROBO lagged it by 9.1%. The page said the hedge was
  the better way to take the limits; it now says the edge was the names (failure log).
- **No single pick carries it.** Leaving any one name out of the frozen list moves holding's growth by -0.1 to +4.1
  points a year.

Still not done: a universe with the companies that failed. No source this build can reach carries delisted names.

Also fixed: a v0.42.5 test required the embedded and the published decision to carry the same computed time, which
the first daily run changed; the suite fails against that run's commit (failure log).

Version 0.42.5 answers an outside buyside audit (Nov 11, 2026): thirteen findings, each reproduced before anything
was changed. Fixed, with a test for each:

- **The gate could undo the risk budget.** The engine found the largest exposure inside the budget, then the evidence
  gate blended the answer back toward 1.00x without checking 1.00x against the budget (budget 3%, gate shut: optimum
  0.45x, final 1.00x, shortfall 6.6%). The final size is now capped at the largest exposure inside the budget, in the
  engine, the walk-forward path and the page. The live call was not affected.
- **The track record now pays for its rebalancing.** The equal-weight book is restored to its weights daily; only
  each January's change of names was charged. Turnover for holding goes from 0.19x to 3.58x a year. Restated on the
  same prices (through Nov 5, 2026): the call's Sharpe 0.775 to 0.767, holding 0.883 to 0.878, full size with the
  call's short 0.950 to 0.926 (this one also now shorts what the ledger logs, in 5% steps). Before and after are on
  the Track record desk.
- **The modelled put is bought before the month it protects.** It was priced at the month's first close and paid on
  the whole month. Bought at the prior month-end close, its variance cut by regime moves from 26% to 38% to 28% to
  39%; the conclusion stands.
- **Paper orders fill after they are written.** The first nine fills used the previous day's close. An order now
  rests until the close of the first exchange session that ends after it was written and fills there; decision,
  order, pricing close and fill each carry a time. The nine fills are kept and marked.
- **One decision on every surface.** Home showed an 84% short, the ledger 85%, search 86%. Every surface now quotes
  the ledger's entry by its id; the exact minimum is a detail beside it.
- **Limits mean limits.** The frontier's 0.5% tolerance is gone (a 25.09% drawdown had passed a 25% cap).
- **An exchange calendar** (`buildout/sessions.py`, standard library, checked against the NYSE's published dates for
  2026 to 2028) for the ledger's effective date, the staleness check and the trader's window.
- **The page loads the published decision** (`data/decision.json`) and prefers it when its content hash differs; the
  Status desk lists which copy of each package is on screen and how its fetch ended.
- **Words.** Expected shortfall is the average loss across the worst 5% of months, not "the worst month in twenty".
  The Execution desk says which system can send an order, to which account, on whose approval.
- **One document.** The published page had two nested document skeletons; it now has one.

Not changed, and open: the candidate universe is still chosen with hindsight (now labelled as such everywhere, and
measured in v0.42.6); the
drawdown cap still comes from a constant-volatility simulation; cash is still proxied by the two-year yield; the
PSQ and VIXY version of the call has no record of its own; prices are still last trade before midnight UTC, not the
official close. The audit's redesign items (five destinations, a smaller payload, typography) are not started.

Version 0.42.4: the trader acts on the call in force today (the newest ledger entry whose effective date has come);
it had taken the newest call, which takes effect tomorrow, so the paper bot was refused on every pass and never
traded. A live broker needs `armed = true` in every mode, and trades in manual mode until the evidence gate opens
(60 paper days with a position, 5 live tickets filled under per-ticket approval; constants in `buildout/trader.py`).
MIT license. Feature freeze: the daily run, the paper bot and fixes continue.

Version 0.42.3 answers an outside review (Nov 11, 2026). The site builds with no packages installed (the Pages job
installs none, and the ledger had imported pandas, so the public site stopped updating at v0.39.1), with a manifest of
what each deployment serves. A refused paper order no longer changes the account. The direct Robinhood route writes
each order to a journal before sending it and never re-sends one whose outcome is unknown: it reconciles by client id
or waits for the person (`broker resolve`). The buys are sent only if the sells raised the cash. The README is a front
page; this file holds the history.

Version 0.42.2 cleans the Databento pull: a ticker has a first date (SPCX and META named other funds earlier), Meta's
FB years are joined on, and the weekend bars that the feed's UTC day boundary creates are dropped.

Version 0.42 adds the trader (`python -m buildout trader`): the model's recommendation turned into orders under a
mandate you write and sign, in manual, supervised or autonomous mode, through a paper account, through Claude holding
Robinhood's Trading MCP, or through Buildout's own client on that MCP. A public paper bot runs it every weekday. See
docs/TRADING.md.

Version 0.41 adds deep reinforcement learning inside a learned market model (`buildout/deeprl.py`, `python -m buildout
deeprl`): a mixture density network as the world model, a policy-value network trained by PPO on 175 million simulated
months, a planner at decision time, all in numpy with hand-written and gradient-checked backward passes. Judged
walk-forward since 1940 it beats holding, the trend rule and the tabular agent (Sharpe 0.88 with planning against
0.64, 0.75 and 0.73); on the nine-name book it never saw, it loses to the call (0.49 against 0.78), and that is on the
page too.

Version 0.40.1 closes v0.40's open items: no heading skips on any desk, a 9 KB favicon and a
logo a quarter of its old size (the page is 200 KB lighter), spacing for the folded sections, and Treasury
yields through Nov 6 in the track build.

Version 0.40 walks the call forward with the live sizing rule itself (`track.live_rule_path`) and marks the ledger's
calls every trading day (`python -m buildout live`, `site/data/live.json`).

Version 0.39.1 is an audit release: two independent reviews of the page and the engine, every finding fixed and pinned in
`tests/test_v39_1.py`; the track build runs in under a minute.

Version 0.39 adds the VIX as a hedge (`buildout/vixhedge.py`: VIX futures, modelled VIX calls and Nasdaq-100 puts,
marked daily on the book) and execution through Robinhood (`buildout/execution.py`, `docs/TRADING.md`): the logged call
becomes a hashed, risk-checked ticket for a Robinhood Agentic account; Robinhood's own Trading MCP places the orders after
a person approves the ticket id (`/rebalance` in Claude Code; `.mcp.json` connects both servers). Buildout holds no
brokerage credential and places nothing. Paper mode by default; `python -m buildout trade status`.

Version 0.38 turns the model into a dated, auditable track record. `buildout/track.py` walks the call forward month by
month with costs and a point-in-time universe, keeps the backtest, the walk-forward and live paper apart, replays named
weeks, and tests the long bond by inflation and policy regime against puts, short Treasuries, gold, cash and a short
basket of weak AI names. `buildout/ledger.py` is an append-only, hash-chained ledger of calls (`ledger/calls.jsonl`;
`python -m buildout ledger verify`), each governing from the next trading day after it is written; `python -m buildout
reproduce --date YYYY-MM-DD` recomputes a day's call and checks it against the ledger. `scripts/snapshot_v38.py` writes
the monthly tear sheet (`site/tearsheet.pdf`). `buildout/levers.py` is the value-creation model behind the Value creation
desk. Every price pull is validated (`buildout/data/validate.py`, `python -m buildout validate`); dependencies are pinned
in `requirements.lock`; a failed daily step opens an issue.

Version 0.36 adds the Reading room (`buildout/assets/sources/*.json`, `scripts/snapshot_sources.py`): about 130 checked
sources in four kinds, each mapped to the theses and desks it bears on and to what it changes; the railway test
(`accounting.required_revenue`) on the Fundamentals desk; a rewritten Desk narrative; and a second accuracy pass.

Version 0.35 adds the cohort to that lens: Apollo, HPS, Ares, Blackstone, Goldman and Golub through the same queue model
(with the inversion checked on two funds that reported both the fill and the requests), and the listed peers ARCC and
BXSL through the same marks and cover. Blue Owl is the outlier on the queue and the sector on marks; OBDC is the only listed fund in the cohort to have cut its dividend.

Version 0.34 adds the private credit lens (`buildout/private_credit.py`, `python -m buildout credit`, MCP tool
`private_credit`): Blue Owl's manager, listed BDC, non-traded funds and campus vehicles read from filings, with three
gauges (the repurchase queue, where 5% divided by requests reproduces the reported fills; the listed fund's discount as an
asset markdown; the dividend's cash cover without PIK), Fitch's sector default rates, a scorecard, the transmission to
the book's names, and what would flip the lens. Nothing in it is a position.

Version 0.33 makes the daily run reliable: a per-site circuit breaker in the downloader, a time limit on every data
step, FRED's official API when `FRED_API_KEY` is set, and plain errors from the filings engine.

Version 0.32 turns the call into a menu (every size-and-hedge mix that meets the book's limits, with its record,
on the Book risk desk) and tests a volatility-managed sizing rule (`buildout/sizing_rules.py`, Moreira and Muir 2017)
the way the engine tests every rule: against the best of twelve variants, on the Nasdaq-100 future since 1999, on QQQ
since 2017 and on the book's own days. It passed on the long record, with the gain in the two long crashes, and is
adopted as a reading beside the limits, not as the size.

Version 0.31 is the PM edition: five navigation groups (Today, Evidence, Markets, Engine, and a Library index for the
other 30 desks), a Desk that leads with the call and its reason, and folded detail on the longest desks (the Digest, the
theses, the release history). Nothing was deleted; deep links open folded sections.

Version 0.30 sizes the book that is held, not an index (`buildout/book.py`, a Book risk desk second in Today, MCP tool
`book_risk`, `python -m buildout book`). Five independent reviews of the whole system found the same gap: the Desk's call
sized the S&P 500 while the book is nine AI names, and no risk number about those names came from their prices. The book
engine runs the nine names' own daily total returns since 2017 (a public GitHub mirror, split-adjusted, dividends on their
ex-dates) against three outside factors: the Nasdaq-100 (QQQ), semiconductors net of the market (SOXX less its
walked-forward beta), and a 20-year par bond rebuilt from the Treasury's daily par yields (downloaded and cached, never
committed). It reports exposures (exponentially weighted betas; SPCX shrinks toward TSLA), ex-ante volatility and its split,
effective independent bets, one-month expected shortfall three ways (historical, filtered historical simulation,
Student-t), a VaR backtest, the size each limit allows (shortfall budget, volatility target, drawdown cap) and the
binding one, the Nasdaq-100 short that would keep every name inside every limit, hedges tested out of sample on the
book's own days, the engine's episodes and scenarios, worst days, the stock-bond correlation under one stated definition,
and liquidity. The Desk's call is now the decision engine's baseline cut to the binding book limit. The same audit fixed
the decision engine's deflated Sharpe (it printed "nan%"), its stress flip point (20% shown, 33% by the page's own
slider), its timing-alpha t (Newey-West, 1.51 to 1.07), Nasdaq-100 puts priced off the VIX instead of the VXN, a filtered
VaR that zero-filled a name before its listing, betas that went silently NaN on short histories, and an AI factor built
from the book itself. The theses carry dated scorecards, three candidate theses join them, and assumed betas give way to
measured ones.

Version 0.29 adds the futures engine (`buildout/futures.py`, a Futures desk in Markets, MCP tool `futures_engine`,
`python -m buildout futures`, and a weekly `futures-run` workflow). It tests the best known futures premia across 39 liquid
CME futures (equity indexes, Treasuries, short rates, currencies, metals, energy, grains, livestock): carry, trend over 1, 3
and 12 months, basis momentum and, where the CFTC is reachable, hedgers' positioning. Each signal is a portfolio across
markets and one over time, net of trading and roll costs, with a roll never treated as a jump. A signal "still works" only
if it passes Benjamini-Hochberg on the equal-weighted cosine test, beats a passive long portfolio of the same markets,
holds in both halves of the record, holds within asset classes (for the across-markets portfolios) and has paid since it
was published. The long record runs on pysystemtrade's published multiple prices (to March 2024, reachable from the
build workspace); Databento's CME Globex bars with contract definitions bring it to now (`DATABENTO_API_KEY`; the pull
refuses any estimate above $5). The two are run separately, not spliced. The desk also reads the book's hedge: what the
Treasury futures pay to hold today and how they did in the S&P 500's worst months, with their correlation by decade.

Version 0.28 adds the filings engine (`buildout/filings.py`, a Filings desk in Research, MCP tool `filings_engine`,
`python -m buildout filings`, and a weekly `filings-run` workflow). It goes for breadth: every stock in the S&P 500 at
each month end from 2009, about five hundred a month, including those that later left the index (two share classes of
one company count once). Signals come from the SEC's own time-stamped data: insiders' open-market purchases and sales
(the Insider Transactions Data Sets, Forms 4 and 5, since 2006), and accruals, gross profitability, asset growth, share
issuance net of splits, earnings surprise and revenue acceleration from XBRL company facts, each value as first filed.
10-K text similarity is opt-in. A value is used in a month only if it was filed before that month's last trading day.
Each signal is tested by its monthly rank IC against the next one and three months' returns. Its p-value comes from the
monthly IC series by the equal-weighted cosine test, which holds its size in short and autocorrelated series, because
stocks share industries and factors. Then come the IC controlled for size, momentum and value, both halves of the record, a long-short portfolio in
the published direction after costs, Benjamini-Hochberg, random signals (persistent noise and factor tilts) and an
insider-purchase event study. An independent audit found that the first design's reassignment permutation called noise
significant on factor-tilted signals, along with a dual-class crash, a weekend month-end look-ahead and split errors. A
second audit of the fixes found an oversized p in short series, an event-study t that ran too large and a crash with no
insider data; all are fixed, and `scripts/calibrate_filings.py` measures the result across synthetic worlds with no edge. The SEC is not
reachable from the build workspace, so the first real run happens on a laptop or in the workflow (`SEC_USER_AGENT` must
be set). Until then the desk shows the design, the validation and the calibration.

Version 0.27 adds a nowcast (`buildout/nowcast.py`, a Nowcast desk beside the call, MCP tool `nowcast`,
`python -m buildout nowcast`). It goes where edges are usually found: facts published before the reports they predict,
aimed at the book. Inputs are TSMC's monthly revenue (153 months read from TSMC's site, each checked against TSMC's printed
growth), the hyperscalers' capital spending, and peers' reports. The tests cover 552 company quarters of the book and the AI
supply chain since 2017, each dated by its earnings release (599 releases: SEC Form 8-K Item 2.02 dates plus 100 read from
the companies' releases, a sample of 36 confirmed independently). Revenue nowcasts are walked forward against persistence.
Permutation tests then ask whether the market had priced each signal by report day, within seasons (under three ways of
drawing a season) and across quarters, with 240 placebo signals beside them. Nothing passes the multiple-testing cut
across 51 hypotheses. The best lead: peers' recent reports cut the error of forecasting chip makers' revenue by 19% (t 2.4
clustered by quarter). TSMC and capital spending add nothing beyond persistence, and the tests could only see
correlations of about 0.2 or more. So the desk forecasts each holding's next report and does not call it a trade. Two
independent audits reshaped it before release: they replaced volume-based report dating with the actual release dates,
and showed that two strong-looking chip results depended on how a season was drawn.

Version 0.26 adds an edge lab (`buildout/discovery.py` part two, `buildout/unusual.py`, an Edge lab desk, MCP tool
`edge_lab`, `python -m buildout edges`): a hypothesis factory in the spirit of "weird edges all over the world, from
unusual data". It invents 43,247 candidate edges from 70 world markets, their own histories, every other market and 89
unusual and computed series (climate, oceans, the sun, storms, shipping, the calendar), each lagged to when it was
knowable. Then it tries to kill them. Each candidate is run beside 129,741 hypotheses on fake markets (the whole rule
library on block-shuffled returns) and 300 fake signals. Its p-values are calibrated on those fakes before
Benjamini-Hochberg, and composites must beat their own parts. It must also pass breadth, validation and costs, and an
edge counts as tested only if most of its markets trade in the test years. 5 distinct edges survive, against fewer
than 1 expected by luck. None can be tested after 2017 because their IMF markets end then. The search replayed with
data through 2010 gives 6 survivors, and all 6 made money in 2011 to mid-2017: book Sharpe 1.61 after costs, about 3
independent bets, on spot research prices rather than tradeable futures. That is a replay, not an independent test,
because those years were the main search's validation years. An independent audit and a second pass before release
cut the first run's 65 survivors (and its 0.59 book Sharpe) to these numbers, and the desk shows the before and after.

Version 0.25 makes the engine reason and lets other fields grade it. `buildout/reason.py` deduces with proofs over the
mind's typed links and over the decision policy (today's call is derived with every flip point), induces rules on data
before 1961 and tests them after (4 of 30 survive), abduces, and invents regimes and predicates (none beat the mean out
of sample). Five research agents read Taleb's works, the legendary traders, actuarial science, weather forecasting and
big data; five checkers verified 532 entries; 43 principles became tests and 2 hold in both halves of the record.
`buildout/crossfield.py` scores the monthly forecast like a weather service (CRPS, PIT, coverage, skill) and backtests
the tail like an actuary (generalized Pareto, Kupiec, Christoffersen, Acerbi-Szekely, ruin); five borrowed upgrades to
the core were tried and none adopted. The ML ensemble's skill moves from -6.0% to +4.0% and the RL lab's pooled agent
to Sharpe 0.74; every sizing variant counts in the gate (28 strategies). The math shows by default.

Version 0.24 deepens the research, explains the engine simply and answers an audit. Five research agents gathered
175 dated, linked items (the tape, capex and earnings, AI credit, the Fed and inflation, power) and a sixth 35 verbatim
quotes; independent checkers reopened every source (20 corrected, 1 failed and dropped); the store holds 780 items and
302 quotes (`scripts/snapshot_v24.py` writes the Digest desk). A How it works desk explains the engine with live numbers
and a replay since 1940. An auditor agent read every desk as a PM would and returned 70 findings. The first was the
engine's own: the trend overlay's factor was chosen on the full record. `decide.overlay_study` now walks the choice
forward (10-year burn-in, re-chosen every 12 months); walked forward it cost expected utility (t -2.29), so no overlay
is adopted and its four scalings count in `N_TRIED` (12). Every desk now shows the one governing size beside its own,
Today lists limits and breaches, one correlation measure is named as in force, and the level store is dated.

Version 0.23 names the system and counts what it has learned. The mind, the brain, the atlas and the decision and
portfolio engines are layers of one engine whose product is its parameters, Theta: every matrix, vector and scalar an
algorithm shaped by optimising a stated objective on stated data. `buildout/parameters.py` inventories them from the
engines' own outputs (desk "Parameters", `python -m buildout parameters`, MCP tool `parameter_inventory`, a daily
`parameters` engine): 22 objects and about 598,000 numbers, each with its shape, optimiser, objective, data, refit
schedule and the desks it feeds; the decision core (regimes, forecasters, allocation, portfolio, learner) is 2,850
numbers and the rest is the knowledge graph's 64-eigenvector spectral map. The eleven constants set by hand are listed
apart with their reasons. The trend rule, which beat holding on Sharpe and drawdown while the gate benchmarked against
holding, is resolved on the record (`decide.overlay_study`): of five scalings of exposure below the 10-month average,
0.50 is the deepest drawdown cut that keeps holding's expected utility (worst drawdown 36% against 52%, Sharpe gain 90%
range +0.02 to +0.17), adopted as an overlay on the gated call; the trend is on today, so the call stays at 1.00x and
would fall to 0.50x if it broke. The landing page is one screen: the sized call as the headline, a six-number call
board, the engine's six stages with today's values, the parameters and the codebase counted, and where the engine plugs
into a fund; its other sections moved to the desks that own them. Navigation is six groups (Today, Engine, Markets,
Research, Workshop, Methods), and the mind carries a node for every parameter object (8,728 nodes).

Version 0.22 asks whether the shape of the market says anything (`geometry.py`, desk "Geometry", `python -m buildout
geometry`, MCP tool `geometry_engine`). Every 36 months of stocks, 10-year Treasuries and gold is a covariance matrix, a
point on the curved space of positive-definite matrices: rolling covariances for all windows at once from cumulative
sums of outer products, matrix logarithms through batched eigendecompositions, every pairwise log-Euclidean distance from
one Gram matrix, affine-invariant distances (which ignore units and mixing of the assets) from batched eigenvalues, a
classical multidimensional-scaling map of 150 years, and Frechet means by era. Random matrix theory on the atlas's 27
world-market series finds 2 eigenvalues above the Marchenko-Pastur noise edge (the dollar, then oil and rates);
persistent homology of their correlation geometry (H0 from the minimum spanning tree, H1 by reducing the Vietoris-Rips
boundary matrix over the two-element field) and the absorption ratio are tested as warnings of 10% falls; sliced
Wasserstein distances compare whole distributions; the Levy area of the stock-bond path measures who moved first;
detrended fluctuation analysis gives the Hurst exponent by era; and the volatility drag is measured decade by decade.
Every claim is walked forward and its p-value corrected with the others (Benjamini-Hochberg). The decision engine gains
a fourth return-density model, geometric analogs (`decide.geo_walk`), and its bonds now run to 2026 with the GS10
splice. Results: of 8 claims, 1 survives a 10% false-discovery rate: the analog model beats the long-run average's
predictive log score (t 4.0) and model averaging gives it 12% of the weight, but a placebo of 8 windows drawn at random
does as well (geometry over random t -0.2): the gain is the fatter tails of a mixture, not the resemblance, so analog
point forecasts (skill -15% for returns, -26% by whole distributions) are not used. The book stays at 1.00x. Also in
this version: a Games desk bug fixed (two top-level functions shared a name; the assembler now refuses that), stale
counts and dates refreshed across the page, the code viewer and background desk building made incremental, and dead
code and CSS removed. A second, independent review (60 findings) then drove a register and consistency pass: one
governing equity size on Today with the other rules as cross-checks, the capex signal on the five builders' trailing
ratio, the rate-of-change and bond-tape column bugs fixed, every static level on the Oct 21 close, evidence grades as
quiet dot marks rather than pills, and a standards-mode skeleton on the raw page.

Version 0.21 rebuilds the heaviest parts of the engine around matrix multiplication, the operation AI hardware is built
for (prompted by DeFi Education's note on Pearl, a blockchain whose proof of work is that same math). The regime filter,
which carried odds forward one month at a time, is now a scan of matrix products (`infer._scan`, `forward_backward`):
because the forward recursion is a product of matrices and products are associative, every month's odds come out of
log2(T) rounds of batched multiplication, the backward pass is the same scan over suffixes, and every random start of a
fit runs in the same batch. The five-network ensemble trains its members side by side (`nn.DeepEnsemble(batched=True)`,
written by a subagent, identical to sequential training bit for bit). Measured on the build machine: the decision
engine rebuilds in 33 seconds instead of 93 and the portfolio engine in 9 instead of 24, with the same findings to the
last digit; the forward-backward pass is about 3x faster and agrees with the loop to about 1e-14. The mind's graph is
one sparse 9,429 by 9,429 matrix (`Mind.walk_matrix`); many questions think at once as one product with a matrix of
questions (`spread_many`, `think_many`), which gives the board: the mind's verdict on all 27 claims it weighs in one
pass (`python -m buildout board`, MCP tool `mind_board`, and live in the page). A 64-eigenvector map of the graph is
about 9x faster per question but changes half of the top twenty answers, so it is used only to find related ideas
(`Mind.related`, `python -m buildout related c:kalman`). A new desk, The shortcut, explains and measures each of these,
shows the brain's every-shock-against-every-holding matrix, and covers Pearl with facts from Alea Research and Bankless.
`python -m buildout bench` now includes the matrix benchmarks.

Version 0.20 widens the decision from a stock weight to a portfolio and adds a layer that chooses between whole
decision processes (`portfolio.py`, desk "Portfolio", `python -m buildout portfolio`, MCP tool `portfolio_engine`). Real
monthly returns on stocks, 10-year Treasuries (Shiller's long rate spliced with the GS10 series to 2026) and gold feed a
hidden Markov model of all three together (`infer.mvhmm_*`: full covariance, warm-started refits, states by BIC), so each
regime carries its own stock-bond correlation. Mixes on a grid are chosen by expected CRRA utility, integrated exactly on
343 Gauss-Hermite nodes per state, inside the 12% expected-shortfall budget. Eight policies are walked forward since 1940
with costs (hold, 60/40, risk parity, the trend rule, the regime allocation, its stock-only twin, the gated engine and a
Hedge learner over six of them with a learning rate fixed in advance). Results: timing the three assets by regime earned a
Sharpe of 0.50 (worst drawdown 62%) against 0.64 for holding stocks (52%) and 0.65 for 60/40 (37%); the learner reached
0.66 with a worst drawdown of 41%. Deflated for the nine policies tried, the chance the best has a real edge over holding
is 1%, so the decision stays at all stocks. Next month is most likely the calm-bull state (94%), where stocks and
Treasuries have moved together (correlation +0.15). A regime-switching bootstrap simulates ten years 5,000 times from
today's odds with real historical months: all stocks reach a median 2.12x real (5% to 95%: 0.93x to 4.60x) with a 38%
chance of a drawdown deeper than 30%; 60/40 1.75x (1.05x to 2.90x) with 8%. Today's mixes are replayed through eight
drawdowns since 1929. The decision engine also runs in the page (`site/src/dxlive.js`, checked against
`decide.what_if` to 1e-12): sliders for the stressed regime's odds, the 12-month forecast, risk aversion, the risk budget
and the evidence behind the gate. The mind answers "what should the book do", "what regime are we in" and what-ifs on
them in Python and in the page. Under the hood is now a code reader (taller, wrapped, highlighted, a definition jump
list, copy, full screen), and a reviewer agent's 25 findings across all 41 desks were worked through.

Version 0.19 turns the harness into a decision engine: one pipeline from data to a sized, explained decision, walked
forward from 1940 (`decide.py`, desk "Decision engine", `python -m buildout decide`, MCP tool `decision_engine`).
Data: 1,868 months of US stocks with the 10-year yield and a 10-year bond's return built from it. Features: the ML lab's
eight. Models: the historical mean, ridge, the restricted combination and a deep ensemble of five small neural networks
(`nn.py`: numpy only, backpropagation checked against finite differences to about 1e-7, dropout, weight decay, Adam,
early stopping on the newest fifth of the data, quantile and logistic losses, a purged walk-forward), stacked with
non-negative weights fit only on forecasts whose outcome was known. Inference (`infer.py`): a Gaussian hidden Markov
model of regimes (Baum-Welch with several starts, states by BIC, refit every five years, filtered so no decision sees
the future, means shrunk toward the long-run mean), Bayesian online changepoint detection, a Kalman filter on the
stock-bond beta, and dynamic model averaging of the return models by their discounted predictive log score. Decision:
the exposure from 0 to 1.5x that maximizes expected CRRA utility of next month's wealth under the averaged mixture, with
risk aversion set once on 1871 to 1939 data so holding is optimal in an average month, inside a 12% monthly expected-
shortfall budget; then an evidence gate scales the move away from 1x by the engine's own walked-forward utility gain
over holding, deflated for the strategies tried. Today the engine's optimum is 1.5x (a calm regime, 79% likely next
month) and the decision is 1.0x: since 1940 its departures from holding earned a timing alpha of about 1.5% a year
(t 1.8) but did not make a risk-averse investor better off (utility t 0.4 against the 1.1 the best of seven useless
strategies would show; Sharpe 0.64 against 0.64). The desk shows each input's weight, what drives the optimum (leave
one out), what would flip it, its distribution over 2,000 draws of regime, model and forecast, the value of knowing the
regime, a Bayesian hedge selector by regime and trend, and a conservative reinforcement-learning check (a bootstrapped
ensemble of fitted-Q agents acting on the lower confidence bound: Sharpe 0.65 with a worst drawdown of 31% against 52%,
at about half the exposure). The neural networks lose to the mean out of sample (skill -37%, Diebold-Mariano t -2.6),
like every flexible model before them; the stack gives them 11%. Seventeen planted-answer tests cover the new parts.

Version 0.18 makes the engine stronger and the page easier to read. The mark is the Today desk's rosette, the green lotus, drawn from the same curves (`scripts/make_logo.py` writes it as an SVG symbol and the page icon). The layout follows the firm and product sites: a centred navigation band, 44-pixel pill buttons, and a floating desk bar with the way back, the map and the way on. The engine gains a framework in `buildout/core/`:
a content-addressed cache (`cache.py`: results keyed by the source of the code and a canonical hash of the data, written
atomically with a checksum, corrupted entries dropped and recomputed, network inputs served from the last good copy when
a source fails), a parallel runner (`runner.py`: engines ordered by the files they read and write, each in its own
process with a time limit, retries with backoff, output contracts from `contracts.py` and the previous good files
restored when an engine fails, hangs or writes a bad file), structured logs (`log.py`), a health check
(`python -m buildout doctor`) and a benchmark (`python -m buildout bench`). Measured on this machine: the mind rebuilds in
1.6 seconds instead of 12 with a warm cache; a question takes about 0.05 seconds in Python instead of 0.4 (vectorized
recall and spreading activation); the offline engines run in about 5 seconds instead of 19; the page does about half the
main-thread work at load (2.3 seconds instead of 4.5) because it builds the desk you open first and the rest in idle
time. The page is set in EB Garamond, inlined under the SIL Open Font License; every desk opens with what it answers,
when to open it and how to read it, ends with the next desk, and numbers its sections; a map (press 0) lists every desk
by the question it answers; the desks are reordered so each group reads from the answer to the method. The Vim and
Emacs clients are rewritten (asynchronous jobs, a results buffer, commands for every engine; see Editors). A real bug
in the X feed reader (an import that shadowed `urllib`) was found by the new lint pass and fixed.

Version 0.17 does two things. First, bonds broken down to what they are: `bondlab.py` reprices every Treasury ETF
(SHY, IEI, IEF, TLH, TLT, EDV, ZROZ) bond by bond at any 10-year and 30-year yield on today's Treasury par curve. Each
fund is an equal-face ladder centred on the issuer's reported average maturity, with one coupon calibrated so the
ladder's duration equals the reported duration; the curve moves so the 10-year and 30-year land exactly where you set
them and today's hump is kept. If both go to 4%, TLT goes from $80.24 to about $99 (+23.5%); at 6%, about $73
(-8.8%); the duration rule alone would miss about 3 points of convexity. It reports the 12-month return with coupons
and roll, the break-even yield rise, a heatmap of every pair of yields, today's tape against the model (TLT +1.53%
predicted for the midday move, +1.73% reported), and how stocks have moved per point of yield by inflation band since
1871: in the middle band, where inflation now sits, stocks fall about 2.7% per point of yield rise (t -2.4).
`python -m buildout bonds --y10 4 --y30 4`, the MCP tool `bond_scenario`, and the mind all answer "if the 10-year and
30-year go to 4%, what is TLT?". Second, why the complex models backtested better and forecast worse, measured by
`complexity.py`: in-sample R squared rises toward 100% with complexity in every family while out-of-sample skill
falls; 1,710 overlapping months hold about 142 independent observations; all eight predictors explain
10.5% in sample while ordinary least squares with eight predictors costs about 5.6% out of
sample; a regression fitted before 1950 put a weight of -20.8 on a 10-year yield that later tripled; the CAPE slope
drifts; Stambaugh's bias moves its p-value from 0.03 to 0.12; and on planted data complexity pays only when the signal
is strong and genuinely nonlinear. The mind grows to 8,598 nodes and about 34,700 links: 4,295 concepts (eight writer
agents, a ninth fact-checking 958 entries), every month since 1871 with its eight nearest analogs and what followed
(`chronicle.py`), 25 named episodes, the Treasury ETFs, the desks, and similarity links between concepts; it answers
history questions ("what happened in 1974", "months like now") directly. `python -m buildout history "black monday"`
and the MCP tool `market_history` do the same.

Version 0.16 makes data the focus. `datahub.py` reads Databento (split-adjusted daily OHLCV and futures), Yahoo's
chart API, Stooq, the SEC's XBRL company facts, the Treasury's par curve, the CFTC's traders-in-financial-futures and
FRED behind one interface, tried in priority order per ticker with the answering source recorded, plus a connection
check (`python -m buildout connect`). `technicals.py` is a tested technical-analysis library (moving averages, RSI,
MACD, Bollinger, ATR, ADX, stochastic, Williams %R, CCI, TSI, Ichimoku, Supertrend, parabolic SAR, Keltner, Donchian,
OBV, money flow, Chaikin money flow, VWAP, swing levels, Fibonacci, pivots, divergences, the trend template and
relative strength) with an event study of thirteen signals on each asset's own history (Newey-West t, Benjamini-
Hochberg) and a composite that weights each signal by its evidence. `statements.py` turns company facts into annual
statements and computes margins, ROIC, cash conversion, accruals, capex against depreciation, growth and its
acceleration, the Rule of 40, Piotroski F, Altman Z'' and Beneish M, marking unknown what the filings do not carry.
`rl.py` is a reinforcement-learning sizing agent (fitted Q iteration over trend, volatility, valuation and drawdown,
walk-forward from 1940): it does not beat holding, and the 10-month trend rule beats both. `ml.py` adds the Rapach-
Strauss-Zhou combination with Campbell-Thompson restrictions, the first model to beat the historical mean out of
sample (+2.5% skill, t 1.45), and an accuracy-weighted ensemble. The Edge desk adds a distribution scorecard of each
holding's own disclosures. The page adds a Technicals and fundamentals desk with a broker-CSV reader that runs in the
browser (Robinhood, Schwab, Fidelity exports); `python -m buildout positions export.csv` does the same locally.
The mind's layout is three times faster and the page no longer runs the solver at load (about 5.4s to 1.6s).

Version 0.15 asks how far to trust any model, including its own. `ml.py` scores six machine-learning models (CAPE
regression, ridge, random forest, gradient boosting, nearest analogs, an ensemble) on forecasting 12-month real returns
and 15% falls every month since 1940 with purged walk-forward refits, against the historical mean with Diebold-Mariano
tests, plus combinatorial purged cross-validation and the probability of backtest overfitting, conformal intervals with
measured coverage, calibration, permutation importance, analogs and novelty. None beats the mean; the page says so.
`assumptions.py` answers a PM's complaint that quants' assumptions break in the real world: it registers what each
engine model assumes, tests it on the data (fat tails, dependence, structural breaks, the stock-bond correlation by
inflation regime, crisis correlations), finds the breakpoint at which each conclusion flips (the TLT hedge's
correlation line, the trend rule's cost and delay, Kelly across windows), measures Taleb's kappa and the Taleb-Douady
fragility of each hedge structure, reruns decisions in 400 block-bootstrapped worlds, and triages any backtest Sharpe
for costs, published-anomaly decay, the variants tried (deflated Sharpe) and the minimum backtest length.
`damodaran.py` holds the implied equity risk premium and the narrative-to-numbers DCF. The mind grows to 2,614 nodes
and about 5,600 links (606 concepts, 418 checked items including 23 profiled information sources, 213 economies, the
S&P 500 companies, ML models and tested assumptions) and gains a belief network over thirteen claims for what-if
questions. The page adds the ML lab, Reality check and Edge desks, Vim and Emacs key modes with a command line;
`editors/buildout.vim` and `editors/buildout.el` ask the engine from either editor.

Version 0.14 makes the brain and the engine one mind, an order of magnitude larger, and gives it a reasoning loop.
`mind.py` joins, in one typed graph of about 1,500 nodes and 3,800 links: 547 concepts with definitions, formulas and
relations (`ontology.py`), the atlas's 100 market nodes and their learned causal links, 268 facts and papers checked
twice on their sources (`assets/knowledge.json`), 371 verified quotes, every Python module with its
imports as links, the lab methods and the MCP tools, 48 economies with their currencies and exports, and 107 signals
(evidence with a direction, a strength and a reliability). Asked a question, it recalls by BM25 and exact names,
spreads activation by personalized PageRank, frames the claim, weighs the evidence in log-odds with a family discount,
gives a leave-one-family-out range and the hinge, traces causal chains to the book over the atlas's links and proposes
an action it never executes; the page runs the same code (`site/src/mind.js`), held equal by tests. `labs.py` tests
trading claims on 156 years (the 10-month and 200-day rule with a bootstrap, a max test and a deflated Sharpe,
corrected for monthly averaging; RSI, MACD, Bollinger, golden cross; CAPE and P/E out of sample; Markov regimes;
GARCH; cointegration; variance ratios; Sell in May; Holm and Benjamini-Hochberg). `games2.py` holds the card room's
exact math: a seven-card evaluator and seeded equity, pot odds, Kelly and ruin, Rubinstein and Nash bargaining, the
best haggling ask, IRR, TVPI, PME, the Takahashi-Alexander J-curve and the theory of storage. The page adds the Mind,
Labs, Card room, Under the hood (the engine's source) and Agents desks, and 31 plain-English hard questions.

Version 0.13 grows the brain by an order of magnitude in what it measures. `atlas.py` reads every monthly series it can
reach (the GitHub mirrors of the public datasets everywhere; FRED as well in the daily Action), learns the structure
with the graphical lasso (extended BIC) and stability selection (with a bound on false links), orients each link by
its non-Gaussian signature (pairwise LiNGAM), fits a structural VAR pruned by its own t-statistics, and computes
impulse responses, Diebold-Yilmaz connectedness (and a rolling index), communities, PageRank and total effects, regime
flips and an out-of-sample test. The core map's judged concepts and holdings join it, so one brain carries both: 100
nodes in the snapshot (72 series), about 130 in the daily run. The landing page shows the whole brain month by month;
the Atlas desk explores it.

Version 0.12 put the brain on the landing page and made it check itself. The landing desk animates a shock
travelling the 34-node graph one order at a time, x_k = W'x_(k-1), with the arithmetic beside it: the largest flows of
each step, the running sum converging on the Leontief limit at the rate of the spectral radius, and 300 Monte Carlo
worlds. `brain_robust.py` scores five rival world models for every measured equation out of sample from 2000, stacks
them (Yao, Vehtari, Simpson and Gelman 2018), puts adaptive conformal error bars on the result (Gibbs and Candes 2021),
and gives each measured link its robustness value to an unseen common cause (Cinelli and Hazlett 2020). `voices.py`
answers a question or claim with verbatim, dated, sourced quotes from legendary and current investors, arranged from
extreme bear to extreme bull; the page runs the same retrieval, held equal by tests, and never writes a quote.

Version 0.11 made the engine decide, and the page its harness. `ooda.py` runs Observe, Orient, Decide, Act into one
record (`ooda.json`): what moved and which world it fits; the explanations and what each asset did in stocks' worst
months; the solver with and without doubt; a hedge book of nine prebuilt hedges you can switch on or off, with an
advisor that enumerates every combination (`hedgebook.py`); an action per position run through outside view, inside
view, pre-mortem, margin of safety, reversibility and kill criteria; and proposals with a date to look again.
`valuation.py` reads each price as a requirement: accounting quality, the 10-year growth a reverse DCF needs, and how
often companies of that size ever achieved it (the Base Rate Book), with the case the price is right and wrong in
points of required growth. `causal_stats.py` adds Granger tests, partial correlations, tail dependence and crisis
behaviour. `engine.py` registers every engine and runs the offline ones into `engines.json` with input and output
hashes; the page's Engine room renders it.

Version 0.10 made the engine robust. Every measured link is re-estimated with Huber regression and Newey-West
errors, with each month's exact influence and the number of the most influential months whose removal reverses its
sign (`robust.py`): the 2022-on 10-year-to-stocks link the hedge rests on reverses on three. The solver gains a
distributionally robust mode, the best worst case over every set of scenario odds within a KL radius, with the price
of that protection (`reasoner.solve_robust`). Each book run adds block-bootstrapped intervals, the probability of
backtest overfitting across 30 neighbouring hedge rules, a plateau check on the chosen thresholds
(`analytics/robust_bt.py`), and a price screen for bad prints, frozen feeds and gaps (`data/quality.py`).

Version 0.9 made the brain check itself and answer questions. It asks which world the readings come from (Bayesian
model comparison across the two regimes), how surprised it should be (Mahalanobis distance, exact leave-one-out),
what would have happened otherwise (counterfactuals that keep today's evidence, and but-for shares that add up), which
channels carry each cause to the book (every walk, summing exactly), and how a bad quarter most plausibly happens
(reverse stress on the graph). It also learns from the data instead of assuming: DirectLiNGAM tests the causal order
(`discovery.py`) and a Kalman smoother tracks every measured link month by month. On today's data both say the 2022
stock-bond break may be fading. "Ask the brain" lets Claude answer questions in words using only numbers from the
page's own functions, each call listed.

Version 0.8 answered the fifth project review and made the brain think. The brain now reasons from what moved to
why (`thinking.py`): abduction finds the root shocks that best explain every reading at once, single-cause
explanations are ranked by exact Bayesian evidence against "noise only", predictions carry standard deviations,
criticism names the reading the map cannot explain and the link most to blame, the next observation is the one with
the most mutual information, and doing (cut the node's causes) is kept apart from seeing. It has 34 parts and about
110 links, down to each holding and the book. A Field desk (`field.py`) turns anecdotes into dated, sourced
observations on three clocks, compares competing explanations and ranks the evidence that separates them, registers
ten unusual indicators before testing them, and watches expected events without reading silence as news. Today shows
what each headline read before, and says so when nothing moved. The engine is also an MCP server
(`mcp_server.py`): sixteen research and proposal tools for any assistant, none of which can place an order. Without
Databento's paid adjustment factors, the book run falls back to a public split table and estimated bond-fund income.

Version 0.7 answered the third project review. It fixes the accounting (one NAV and return convention, costs in
the first return, Sharpe over accrued cash, next-session fills, every variant on the same dates beside a cash-only
baseline), puts every decision under a versioned policy shared by the recommendation and the backtest
(`policy.py`), makes the hedge line earn its place out of sample or come back as "no reliable threshold", builds
one effective fundamentals dataset, and adds an engine that reasons: tempered Bayes over seven scenarios, a
constrained growth search, a zero-sum game against Nature, value of information and reverse stress
(`reasoner.py`), and game theory for the capex race, crowded exits, informed trading and prediction-market
ladders (`games.py`). The page leads with "How reliable is your bond hedge in this regime?" and labels every
number Observed, Estimated, Assumed, Historical pattern, Hypothesis or Unavailable.

Version 0.6 added the brain (a signed network of the financial system that carries any shock or assumption to
its fourth-order effects, with eleven links measured in two regimes), Noteworthy (an asymmetric-information feed
scraper over Substack, Telegram, X, Reddit, Hacker News and the wires), prop trading and market making desks, and
the 2026 buyside field manual as engine modules. Version 0.5 added the decision layer: every reading becomes a
written rule, a sized action, a confidence and a distance to a flip, and every decision can be logged and scored.
