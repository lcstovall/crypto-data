# Data and methods

All timestamps and daily boundaries are UTC. The market pair is DOGE/USDT;
USDT prices and quote volume are treated as approximately USD in the paper.

## Sources

- [CMJ: Elon Musk tweet archive](https://github.com/cmj/elontweets/blob/main/elonmusk-all-tweets.csv).
- [NKT Codes: Crypto Hourly Data](https://github.com/nktcodes/Crypto-Hourly-Data).
- [Binance Spot API: Kline/Candlestick Data](https://developers.binance.com/docs/binance-spot-api-docs/rest-api/market-data-endpoints#klinecandlestick-data).
- [Binance Public Data: Spot market archives](https://github.com/binance/binance-public-data).

`raw/` retains the downloaded tweet archive and original plus supplemental
DOGE hourly candles. The two DOGE files overlap; the hourly figure script
deduplicates candle timestamps, preferring the supplemental file. The raw
minute archives are not stored in this repository.

## Frozen analysis inputs

The figure and model generators run offline from these saved inputs:

| Input | Purpose |
|---|---|
| `processed/matched_crypto_tweet_activity.csv` | Matched event/control activity snapshot for Figure 1. |
| `processed/tweet_sentiment_analysis.csv` | Tweet times and labels used to select Figure 2 event hours. |
| `processed/quiet_time_matched_event_rows.csv` | Candidate tweet bursts used for Figure 3. |
| `processed/crypto_event_prepost_pairs.csv` | Minute-candle pre/post returns joined to Figure 3 candidates. |
| `processed/daily_tweets_doge_counts.csv` | Daily market data and tweet counts used by Figure 4 and its metrics. |

These are historical intermediate snapshots, not a fully reproducible
raw-to-snapshot pipeline. Some were originally constructed from data requiring
both BTC and DOGE observations; retaining the snapshots preserves that sample
even though the retained models use only DOGE market features. Rebuilding the
snapshots directly from raw downloads, including matching and minute-candle
processing, is outside the retained workflow. The archived tweet file and
supplemental prices may also change upstream, so refreshing them would not
necessarily reproduce these results.

## Figure methods and outputs

Run the commands in the [root README](../README.md) from the repository root.
The generators write PDFs to [`figs/`](../figs/) and supporting CSVs to
[`results/`](../results/).

1. `plot_doge_trading_activity.py` filters the matched activity snapshot for
   DOGE-specific text. It averages event/control log growth differences within
   each event date, then exponentiates their mean. The five-minute estimates
   are 14.04 for USDT volume and 19.35 for trade count over eight event dates.
   The vertical bars are 95% t intervals across dates. The source snapshot
   contains matched earlier same-day non-crypto controls.
2. The same script selects 2021 DOGE tweet hours and calculates the geometric
   mean of the positive DOGE trade counts at each hourly offset, with 95%
   normal intervals on the log scale. Multiple tweets in the same hour count
   as one event hour; there are 23 event hours.
3. `plot_prepost_tweet_return_difference.py` intersects the saved candidate
   bursts with matched pre/post rows and plots the 5-minute post return minus
   the 15-minute pre return for 18 qualifying DOGE events. This plotted
   difference is not adjusted using control returns. Candidate rows on or
   after November 1, 2024 are excluded as government-DOGE references; the
   exclusion CSV records any such matched candidates. The mean is date-weighted.
4. The prediction notebook uses the previous seven rows of daily DOGE open,
   average hourly close, close, and hours available, with or without the daily
   total tweet count. It trains linear and random-forest regressions on the
   first 80% of examples and evaluates the last 20%, without shuffling.
   The final day in the input is partial; its last available close is included
   in the full test metrics. The model compares tweet *counts*, not tweet
   sentiment or Dogecoin-specific mention counts.

The minute-window baseline is the close of the last fully closed minute
before the tweet; the post window begins with the minute containing the
tweet. Consequently the measurements are minute-aligned rather than exact
to the tweet's second. The paper's observational estimates are descriptive and
do not establish causation.
