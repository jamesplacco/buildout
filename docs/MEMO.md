# Buildout: investment memo

*Prices through Dec 24, 2026. Written by `scripts/memo.py` from the day's published files and rewritten by each daily run, so it carries the same numbers as the [live site](https://jamesplacco.github.io/buildout/). A model portfolio: not personal positions, not investment advice.*

## Recommendation

Hold **45% of full size** in the nine-stock AI book and the rest in cash, or hold all of it and short Nasdaq-100 futures worth **95% of NAV**. The index short is the call's only hedge.

The size is set by the limit on the loss in a bad year. Fully invested, the book would lose about 51% in a one-in-twenty year, against a limit of 25%. Volatility (34% against 20%) and the loss in a bad month (22% against 12%) are over their limits as well.

Ledger entry 33, made on the Dec 24, 2026 close, in force from Dec 29, 2026.

## What this is

- **A sizing and hedging rule for a concentrated position.** It takes the book as given and answers one question each trading day: how much of it can be held inside three stated risk limits, and what hedge would let all of it be held.
- **Not a stock-picking case.** The memo does not argue that spending on AI infrastructure persists or that these nine companies capture it. That is the thesis the book expresses; this is the discipline for holding it.
- **Not a forecast.** A forecasting model is tested every month against simply holding. It has not earned a say, so it has none.

## The book

| Stock | Weight | Share of risk | Beta to Nasdaq-100 |
|---|---:|---:|---:|
| Nvidia (NVDA) | 14% | 21% | 1.78 |
| Amazon (AMZN) | 14% | 10% | 0.84 |
| Alphabet (GOOGL) | 14% | 10% | 0.82 |
| Microsoft (MSFT) | 14% | 9% | 0.67 |
| Meta (META) | 12% | 10% | 0.90 |
| Tesla (TSLA) | 10% | 12% | 1.47 |
| SpaceX (SPCX) | 8% | 10% | 1.37 |
| Broadcom (AVGO) | 8% | 9% | 1.42 |
| Oracle (ORCL) | 6% | 7% | 1.47 |

Nine names, but close to one bet: 86% of the book's variance is the Nasdaq-100, and the nine behave like 1.3 independent positions. Measured on daily prices from Jan 4, 2017.

## The rule

1. **Measure** the risk of the book held in full, each day, on the nine stocks' own prices.
2. **Apply three limits.** The call is the smallest share any of them allows.
3. **Offer the hedged alternative:** all of the book, with the smallest Nasdaq-100 short that meets the same limits.
4. **Test the other hedges beside the call:** crash cover and Treasuries are measured every day and stay out of the call until their own tests earn them a place.
5. **Record first.** Each call is written to a hash-chained ledger before the session it applies to.

| Measure | Limit | Fully invested today | Share it allows |
|---|---:|---:|---:|
| Loss in a bad year (one-in-twenty, peak to trough) | 25% | 51% | 45% |
| Volatility (a year) | 20% | 34% | 58% |
| Loss in a bad month (average of the worst 5%) | 12% | 22% | 54% |

The limits are set by hand (`config.toml`). Cash earns the 3-month Treasury bill yield (4.46%).

## Evidence

A simulation, not an account: Feb 1, 2018 to Dec 24, 2026, each month sized only on what was known then, trading costs charged. Each January the nine stocks are the most traded of sixteen AI candidates, chosen on earlier data.

|  | Return a year | Volatility | Sharpe ratio | Worst loss | 2022 |
|---|---:|---:|---:|---:|---:|
| The rule | +15.4% | 16% | 0.79 | 23% | −21% |
| The rule with the index short | +16.3% | 14% | 0.93 | 24% | −21% |
| Held in full | +30.7% | 33% | 0.89 | 52% | −48% |
| Nasdaq-100 | +17.7% | 24% | 0.68 | 35% | −33% |

### What the rule adds

Most of the gap to holding in full is that the rule held less. The fair benchmark holds the rule's average share, 49% of the book, every day with no timing.

|  | Return a year | Sharpe ratio | Worst loss |
|---|---:|---:|---:|
| The rule | +15.4% | 0.79 | 23% |
| A constant 49% of the book | +17.3% | 0.89 | 28% |
| Difference | −1.9 pts | −0.10 | −4.5 pts |
| 95% interval | −4.7 pts to +0.8 pts | −0.24 to +0.05 | one history |

The Sharpe difference is not distinguishable from zero. The timing gave up 1.9 points of return a year. The worst loss was 4.5 points shallower in this history, but when the same days are resampled in a different order the two come out about the same (median difference +1.6 pts), so that advantage depends on how the sell-offs unfolded. **The rule is risk control, not a source of return.**

### Did the limits hold

| Measure | Limit | Realized, typical | Realized, worst | Held? |
|---|---:|---:|---:|---:|
| Volatility, over a year | 20% | 16% | 21% | No: over in 11% of windows |
| Loss in a bad month (average of the worst 5%) | 12% | 8% | 20% (the single worst) | Yes: the limit is on the average |
| Loss in a bad year (peak to trough) | 25% | 15% | 23% | Yes: no window over |

Volatility was over its limit in the one-year windows ending Mar 2020 to Feb 2021 (peak 21.4%).

Two of the three held over 8.9 years, out of sample. At its worst the rule used 107% of the volatility limit, 69% of the bad-month limit and 93% of the bad-year limit. The sample is a strong market for these stocks; a weaker one would use more.

### Sized every day, as the live call is

The record above sets the size once a month and holds it; the live call sets it at every close. The same rule, days and costs, sized both ways:

| Sized | Volatility, worst year | Windows over 20% | Bad month (worst 5%) | Worst fall in a year | Return a year | Sharpe | Trading a year |
|---|---:|---:|---:|---:|---:|---:|---:|
| Once a month (the record) | 21.4% | 11% | 8.3% | 23.2% | +15.4% | 0.79 | 2.3x NAV |
| Every day (the live call) | 19.0% | none | 8.1% | 23.7% | +15.0% | 0.80 | 2.1x NAV |

Daily sizing changed the return by −0.4 pts a year after costs (95% interval −1.5 pts to +0.5 pts) and the Sharpe ratio by +0.01 (−0.06 to +0.08), not distinguishable from zero. The headline record stays the monthly one for now; they are the same rule.

**Live record.** 33 calls logged since Nov 4, 2026; −0.0% over 36 trading days. Too short to judge, and the only part of the record that cannot be flattered.

**Reliability.** A call was logged on 32 of the 37 closes since Nov 3, 2026; none on Nov 30, Dec 1, Dec 2, Dec 7, Dec 8. On a missed close the call before it stayed in force; the cause of each is in the failure log.

## What would hurt

| Stated scenario | Nasdaq-100 | Book, fully invested | At the call's size (45%) | Fully invested, with the index short |
|---|---:|---:|---:|---:|
| AI capex digestion (growth scare) | −15% | −30% | −13% | −16% |
| AI financing / term-premium shock | −10% | −20% | −9% | −11% |
| Inflation + hikes (2022 replay) | −20% | −30% | −14% | −12% |
| AI melt-up, yields up | +10% | +25% | +11% | +16% |
| Soft landing, cuts | +8% | +13% | +6% | +6% |

- **The limits are forecasts, not stops.** A gap or a jump in correlation can take a real loss past a modelled one.
- **The size depends on the loss model.** Under seven alternative models of the same limit (fat tails, clustered volatility, no equity premium, today's volatility and others) the allowed size runs from 36% to 45%.
- **The stocks were chosen with hindsight.** The list of sixteen candidates was written in 2026, so companies that failed never appear. Read the record as evidence about the rule, not about the stocks.
- **The index short is a bet on stock selection.** It removes the market's part of a loss and keeps the part specific to these nine.

## Hedges, in order

1. **The Nasdaq-100 short is the hedge in the call.** On the book's own days a short at the book's beta cut its volatility from 30% to 9% and held the worst loss to 24% (47% unhedged). It gave up the index's return, 21% a year, and it leaves the part of a loss that is specific to these nine stocks.
2. **Crash cover is insurance, and is not in the call.** A fixed 1% of NAV a year on VIX calls or Nasdaq-100 puts held two to four months from expiry. In the model a typical year costs 0.8% of NAV. In the 2020 crash the calls were worth +3.4% of NAV at the low and the puts +1.5%; in 2022 they returned −0.6% and +0.0%. It covers a fast crash and little else. In traded prices (Cboe's VXTH and PPUT indices less the S&P 500, a one-month form of the same idea with a larger budget) a typical year cost 7.9 points of return for the calls and 3.6 for the puts. In the 2020 crash they added +61.4 pts and +22.0 pts. The sleeve's own prices are still modelled, so it stays out of the sized call.
3. **Treasuries are a tested method that left the call.** Held only when their correlation says they hedge, long 20-year Treasuries barely moved the book's volatility (29.5% against 29.9%); the worst loss was 50% against 47% unhedged. The bond leg was named in each call but never counted in the record. Today's reading: on.

## What would change the call

- **Size up** when the book's measured risk falls back inside its limits.
- **Crash cover enters the call** if a test on traded option prices confirms what the model shows.
- **Treasuries return** if the bond leg starts removing risk on the book's own days.
- **The rule itself is reworked** if a limit is breached in more than one in twenty one-year windows, or if the comparison with the constant-exposure benchmark turns distinguishably negative.
- **The volatility limit passes that test at the cadence the call is made.** Sized every day, realized volatility stayed inside 20% in every one-year window, at worst 19.0%. The monthly record is outside the line (11% of windows, 21.4%) because it holds a size for a month while volatility rises.

## Limitations

- Today's weights applied to history: the record is what this book would have done, not what anyone held.
- GOOG (class C) stands in for GOOGL; the two trade within a fraction of a percent of each other.
- SPCX has traded since June 12, 2026. Before that its weight is spread over the other names pro rata, and its betas lean on TSLA's until it has two years of its own.
- The rates factor is a 20-year par bond rebuilt from the Treasury's daily par yields, a TLT proxy with duration about 12 against TLT's 16. Cash is the 3-month Treasury bill yield (from v0.51; the 2-year yield stood in for it before, which misstated what idle cash earned whenever the curve was steep or inverted).
- The drawdown cap is read from a constant-volatility simulation (geometric Brownian motion, 4,000 paths) at an assumed drift. It has no volatility clustering, no jumps and no change in correlation, so the 25% is a modelled 95th percentile under those assumptions and not a stop: a real drawdown at that size can be deeper. From v0.44 the page shows the size under fat tails, the book's own days in runs, volatility that moves, no equity premium and higher volatility (sensitivity.py), and whether the cap held in the walk-forward. The call still uses the constant-volatility number.
- The menu's rows are at or inside each limit exactly, in 5% steps of the short. The exact minimum short is reported beside the logged row; the logged row is the decision.
- Hedge legs are measured as futures: their returns are in excess of cash. No transaction costs, no margin, no borrow.

## Check it

```bash
pip install -e ".[dev]" && pytest -q        # the tests need no data and no keys
python -m buildout ledger verify             # recompute the ledger's hash chain
python scripts/memo.py --check               # this memo is what the published files give
```

Method and every hand-set value: [docs/REFERENCE.md](REFERENCE.md). Every mistake found so far: the failure log on the site's Memos desk and [CHANGELOG.md](../CHANGELOG.md).
