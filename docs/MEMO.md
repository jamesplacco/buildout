# Buildout: investment memo

*Prices through Dec 4, 2026. Written by `scripts/memo.py` from the day's published files and rewritten by each daily run, so it carries the same numbers as the [live site](https://jamesplacco.github.io/buildout/). A model portfolio: not personal positions, not investment advice.*

## Recommendation

Hold **45% of full size** in the nine-stock AI book and the rest in cash, or hold all of it and short Nasdaq-100 futures worth **100% of NAV**. No bond hedge.

The size is set by the limit on the loss in a bad year. Fully invested, the book would lose about 51% in a one-in-twenty year, against a limit of 25%. Volatility (35% against 20%) and the loss in a bad month (23% against 12%) are over their limits as well.

Ledger entry 21, made on the Dec 4, 2026 close, in force from Dec 8, 2026.

## What this is

- **A sizing and hedging rule for a concentrated position.** It takes the book as given and answers one question each trading day: how much of it can be held inside three stated risk limits, and what hedge would let all of it be held.
- **Not a stock-picking case.** The memo does not argue that spending on AI infrastructure persists or that these nine companies capture it. That is the thesis the book expresses; this is the discipline for holding it.
- **Not a forecast.** A forecasting model is tested every month against simply holding. It has not earned a say, so it has none.

## The book

| Stock | Weight | Share of risk | Beta to Nasdaq-100 |
|---|---:|---:|---:|
| Nvidia (NVDA) | 14% | 21% | 1.73 |
| Amazon (AMZN) | 14% | 11% | 0.88 |
| Alphabet (GOOGL) | 14% | 10% | 0.83 |
| Microsoft (MSFT) | 14% | 8% | 0.66 |
| Meta (META) | 12% | 10% | 0.94 |
| Tesla (TSLA) | 10% | 13% | 1.56 |
| SpaceX (SPCX) | 8% | 11% | 1.48 |
| Broadcom (AVGO) | 8% | 9% | 1.46 |
| Oracle (ORCL) | 6% | 8% | 1.53 |

Nine names, but close to one bet: 87% of the book's variance is the Nasdaq-100, and the nine behave like 1.3 independent positions. Measured on daily prices from Jan 4, 2017.

## The rule

1. **Measure** the risk of the book held in full, each day, on the nine stocks' own prices.
2. **Apply three limits.** The call is the smallest share any of them allows.
3. **Offer the hedged alternative:** all of the book, with the smallest Nasdaq-100 short that meets the same limits.
4. **Bonds only when they hedge:** Treasuries are added only while they move opposite to stocks.
5. **Record first.** Each call is written to a hash-chained ledger before the session it applies to.

| Measure | Limit | Fully invested today | Share it allows |
|---|---:|---:|---:|
| Loss in a bad year (one-in-twenty, peak to trough) | 25% | 51% | 45% |
| Volatility (a year) | 20% | 35% | 58% |
| Loss in a bad month (average of the worst 5%) | 12% | 23% | 51% |

The limits are set by hand (`config.toml`). Cash earns the 2-year Treasury yield (4.86%).

## Evidence

A simulation, not an account: Feb 1, 2018 to Dec 4, 2026, each month sized only on what was known then, trading costs charged. Each January the nine stocks are the most traded of sixteen AI candidates, chosen on earlier data.

|  | Return a year | Volatility | Sharpe ratio | Worst loss | 2022 |
|---|---:|---:|---:|---:|---:|
| The rule | +14.9% | 16% | 0.77 | 23% | −21% |
| The rule with the index short | +15.4% | 14% | 0.87 | 24% | −21% |
| Held in full | +29.6% | 33% | 0.87 | 52% | −48% |
| Nasdaq-100 | +17.3% | 24% | 0.67 | 35% | −33% |

*The comparison with a constant-exposure benchmark and the check of the limits out of sample are computed by the daily run and appear here after its next pass.*

**Live record.** 21 calls logged since Nov 4, 2026; −4.0% over 22 trading days. Too short to judge, and the only part of the record that cannot be flattered.

## What would hurt

| Stated scenario | Nasdaq-100 | Book, fully invested | At the call's size (45%) | Fully invested, with the index short |
|---|---:|---:|---:|---:|
| AI capex digestion (growth scare) | −15% | −30% | −13% | −16% |
| AI financing / term-premium shock | −10% | −20% | −9% | −11% |
| Inflation + hikes (2022 replay) | −20% | −30% | −14% | −11% |
| AI melt-up, yields up | +10% | +25% | +11% | +15% |
| Soft landing, cuts | +8% | +13% | +6% | +5% |

- **The limits are forecasts, not stops.** A gap or a jump in correlation can take a real loss past a modelled one.
- **The size depends on the loss model.** Under seven alternative models of the same limit (fat tails, clustered volatility, no equity premium, today's volatility and others) the allowed size runs from 32% to 47%.
- **The stocks were chosen with hindsight.** The list of sixteen candidates was written in 2026, so companies that failed never appear. Read the record as evidence about the rule, not about the stocks.
- **The index short is a bet on stock selection.** It removes the market's part of a loss and keeps the part specific to these nine.

## What would change the call

- **Size up** when the book's measured risk falls back inside its limits.
- **Bonds return** as the hedge when they move opposite to stocks again and inflation cools.
- **The rule itself is reworked** if a limit is breached in more than one in twenty one-year windows, or if the comparison with the constant-exposure benchmark turns distinguishably negative.

## Limitations

- Today's weights applied to history: the record is what this book would have done, not what anyone held.
- GOOG (class C) stands in for GOOGL; the two trade within a fraction of a percent of each other.
- SPCX has traded since June 12, 2026. Before that its weight is spread over the other names pro rata, and its betas lean on TSLA's until it has two years of its own.
- The rates factor is a 20-year par bond rebuilt from the Treasury's daily par yields, a TLT proxy with duration about 12 against TLT's 16. Cash is proxied by the 2-year yield (older Treasury files here carry 2, 10 and 20 years only). That overstates what idle cash earned when the curve was steep (2021 and 2022) and understates it when the curve was inverted (2023 and 2024); a bill rate is the right series and is not in use yet.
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
