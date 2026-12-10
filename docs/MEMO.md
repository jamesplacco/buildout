# Buildout: investment memo

*Prices through Dec 9, 2026. Written by `scripts/memo.py` from the day's published files and rewritten by each daily run, so it carries the same numbers as the [live site](https://jamesplacco.github.io/buildout/). A model portfolio: not personal positions, not investment advice.*

## Recommendation

Hold **45% of full size** in the nine-stock AI book and the rest in cash, or hold all of it and short Nasdaq-100 futures worth **100% of NAV**. Bond hedge on: long 20-year Treasuries worth 44% of the stock position, for as long as bonds move opposite to stocks.

The size is set by the limit on the loss in a bad year. Fully invested, the book would lose about 51% in a one-in-twenty year, against a limit of 25%. Volatility (34% against 20%) and the loss in a bad month (22% against 12%) are over their limits as well.

Ledger entry 22, made on the Dec 9, 2026 close, in force from Dec 11, 2026.

**This entry is flagged.** It was sized on the Dec 9 row the price mirror wrote at 17:10 UTC (12:10 pm in New York), before that session closed, on a run whose second source did not answer. It stays in the ledger as written. What the whole session gives is computed by the next daily run. From v0.52 a row for a session that has not closed is dropped before the call is sized.

## What this is

- **A sizing and hedging rule for a concentrated position.** It takes the book as given and answers one question each trading day: how much of it can be held inside three stated risk limits, and what hedge would let all of it be held.
- **Not a stock-picking case.** The memo does not argue that spending on AI infrastructure persists or that these nine companies capture it. That is the thesis the book expresses; this is the discipline for holding it.
- **Not a forecast.** A forecasting model is tested every month against simply holding. It has not earned a say, so it has none.

## The book

| Stock | Weight | Share of risk | Beta to Nasdaq-100 |
|---|---:|---:|---:|
| Nvidia (NVDA) | 14% | 21% | 1.73 |
| Amazon (AMZN) | 14% | 11% | 0.87 |
| Alphabet (GOOGL) | 14% | 10% | 0.81 |
| Microsoft (MSFT) | 14% | 8% | 0.66 |
| Meta (META) | 12% | 10% | 0.92 |
| Tesla (TSLA) | 10% | 13% | 1.58 |
| SpaceX (SPCX) | 8% | 11% | 1.50 |
| Broadcom (AVGO) | 8% | 9% | 1.45 |
| Oracle (ORCL) | 6% | 8% | 1.54 |

Nine names, but close to one bet: 86% of the book's variance is the Nasdaq-100, and the nine behave like 1.3 independent positions. Measured on daily prices from Jan 4, 2017.

## The rule

1. **Measure** the risk of the book held in full, each day, on the nine stocks' own prices.
2. **Apply three limits.** The call is the smallest share any of them allows.
3. **Offer the hedged alternative:** all of the book, with the smallest Nasdaq-100 short that meets the same limits.
4. **Bonds only when they hedge:** Treasuries are added only while they move opposite to stocks.
5. **Record first.** Each call is written to a hash-chained ledger before the session it applies to.

| Measure | Limit | Fully invested today | Share it allows |
|---|---:|---:|---:|
| Loss in a bad year (one-in-twenty, peak to trough) | 25% | 51% | 45% |
| Volatility (a year) | 20% | 34% | 58% |
| Loss in a bad month (average of the worst 5%) | 12% | 22% | 54% |

The limits are set by hand (`config.toml`). Cash earns the 3-month Treasury bill yield (4.38%).

## Evidence

A simulation, not an account: Feb 1, 2018 to Dec 9, 2026, each month sized only on what was known then, trading costs charged. Each January the nine stocks are the most traded of sixteen AI candidates, chosen on earlier data.

|  | Return a year | Volatility | Sharpe ratio | Worst loss | 2022 |
|---|---:|---:|---:|---:|---:|
| The rule | +15.0% | 16% | 0.77 | 23% | −21% |
| The rule with the index short | +15.7% | 14% | 0.89 | 24% | −21% |
| Held in full | +29.4% | 33% | 0.86 | 52% | −48% |
| Nasdaq-100 | +17.2% | 24% | 0.66 | 35% | −33% |

### What the rule adds

Most of the gap to holding in full is that the rule held less. The fair benchmark holds the rule's average share, 49% of the book, every day with no timing.

|  | Return a year | Sharpe ratio | Worst loss |
|---|---:|---:|---:|
| The rule | +15.0% | 0.77 | 23% |
| A constant 49% of the book | +16.7% | 0.86 | 28% |
| Difference | −1.8 pts | −0.10 | −4.5 pts |
| 95% interval | −4.8 pts to +0.8 pts | −0.24 to +0.05 | one history |

The Sharpe difference is not distinguishable from zero. The timing gave up 1.8 points of return a year. The worst loss was 4.5 points shallower in this history, but when the same days are resampled in a different order the two come out about the same (median difference +1.6 pts), so that advantage depends on how the sell-offs unfolded. **The rule is risk control, not a source of return.**

### Did the limits hold

| Measure | Limit | Realized, typical | Realized, worst | Held? |
|---|---:|---:|---:|---:|
| Volatility, over a year | 20% | 16% | 21% | No: over in 11% of windows |
| Loss in a bad month (average of the worst 5%) | 12% | 8% | 20% (the single worst) | Yes: the limit is on the average |
| Loss in a bad year (peak to trough) | 25% | 15% | 23% | Yes: no window over |

Two of the three held over 8.8 years, out of sample. At its worst the rule used 107% of the volatility limit, 69% of the bad-month limit and 93% of the bad-year limit. The sample is a strong market for these stocks; a weaker one would use more.

**Live record.** 22 calls logged since Nov 4, 2026; −4.5% over 25 trading days. Too short to judge, and the only part of the record that cannot be flattered.

## What would hurt

| Stated scenario | Nasdaq-100 | Book, fully invested | At the call's size (45%) | Fully invested, with the index short |
|---|---:|---:|---:|---:|
| AI capex digestion (growth scare) | −15% | −30% | −13% | −15% |
| AI financing / term-premium shock | −10% | −20% | −9% | −10% |
| Inflation + hikes (2022 replay) | −20% | −30% | −14% | −11% |
| AI melt-up, yields up | +10% | +25% | +11% | +15% |
| Soft landing, cuts | +8% | +13% | +6% | +5% |

- **The limits are forecasts, not stops.** A gap or a jump in correlation can take a real loss past a modelled one.
- **The size depends on the loss model.** Under seven alternative models of the same limit (fat tails, clustered volatility, no equity premium, today's volatility and others) the allowed size runs from 34% to 46%.
- **The stocks were chosen with hindsight.** The list of sixteen candidates was written in 2026, so companies that failed never appear. Read the record as evidence about the rule, not about the stocks.
- **The index short is a bet on stock selection.** It removes the market's part of a loss and keeps the part specific to these nine.

## What would change the call

- **Size up** when the book's measured risk falls back inside its limits.
- **The bond hedge comes off** when bonds stop moving opposite to stocks (the 63-day correlation the call reads).
- **The rule itself is reworked** if a limit is breached in more than one in twenty one-year windows, or if the comparison with the constant-exposure benchmark turns distinguishably negative.
- **By that test the volatility limit is due for rework.** Realized volatility was over 20% in 11% of one-year windows, at worst 21.4%. The record sets the size once a month and the live call sets it every day, so the record cannot show whether the daily call would have stayed inside; that test has not been run. Until it has, read 20% as a target the rule has overshot by up to 7%, not as a ceiling.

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
