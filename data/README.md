# Vol3Doge data guide

The processed CSVs compare Elon Musk's archived tweets with hourly Binance spot prices for BTC/USDT and DOGE/USDT. All dates and timestamps are UTC. The current overlap runs from July 5, 2019 through part of November 20, 2026. The final price candle opened at 16:00 UTC and closed at 17:00 UTC; the first and last calendar days are partial.

## Files

- `raw/elonmusk-all-tweets.csv` — tweet archive with IDs, timestamps, text, and URLs.
- `raw/Binance_BTCUSDT.csv`, `raw/Binance_DOGEUSDT.csv` — original hourly OHLCV snapshots through October 19, 2023.
- `raw/Binance_BTCUSDT_2023-10-20_to_latest.csv`, `raw/Binance_DOGEUSDT_2023-10-20_to_latest.csv` — supplemental hourly candles downloaded from Binance's public spot market-data API.
- `processed/daily_tweets_crypto.csv` — daily post counts and daily BTC/DOGE price summaries.
- `processed/tweet_hourly_price_changes.csv` — tweet text, an estimated one-hour BTC/DOGE price movement around each post, and overall / crypto sentiment labels.
- `processed/coin_indicator_audit.csv` — row-count audit of current coin labels against the original and expanded rules.
- `processed/tweet_sentiment_analysis.csv` — tweet-level VADER scores and overall / DOGE-mention / crypto-mention sentiment labels.
- `processed/sentiment_summary.csv` — positive, neutral, and negative counts and percentages for all tweets, DOGE-mention tweets, and crypto-mention tweets.
- `processed/tweet_minute_price_changes.csv` — BTC/DOGE price changes over 5, 15, 30, and 60 minutes after each tweet, calculated from Binance 1-minute candles.
- `processed/minute_window_correlation_summary.csv` — Pearson/Spearman sentiment correlations and positive-vs-negative return comparisons for each short window and coin.
- `processed/crypto_event_matched_windows.csv` — crypto-mention events and their matched same-day non-crypto tweet controls.
- `processed/crypto_event_match_summary.csv` — paired DOGE event-return comparisons, including adjusted p-values.
- `processed/crypto_event_prepost_pairs.csv` — equal-length pre/post minute returns for each crypto tweet and matched control, plus difference-in-differences measures.
- `processed/crypto_event_prepost_summary.csv` — formal estimates for the full sample, 2021, and December 2024–January 2025.
- `coin_detection.py` — shared Bitcoin and Dogecoin mention rules.
- `audit_coin_indicator.py` — compares the current indicator with the original and expanded rules.
- `add_columns.py` — updates the `coin_indicator` field without adding an index column.
- `coin_detection.py` — shared ticker-aware Bitcoin and Dogecoin mention rules.
- `build_datasets.py` — rebuilds processed tables from the saved raw files without network access.
- `update_prices.py` — refreshes hourly candles through the latest completed hour.
- `analyze_sentiment.py` — scores the latest per-tweet CSV and writes the two sentiment outputs.
- `paper_style.py` — shared paper-figure style (serif font, axis styling) and `save_figure()`, which writes SVG, PDF and 600-dpi PNG versions to `figures/`. Used by `plot_event_activity.py` and `anaysis/hourly_tradecount_regression.ipynb`.
- `plot_event_activity.py` — plots the matched event study's DOGE volume and trade-count estimates (all dates and 2021) to `figures/event_study_doge_trading_activity.*`, with the plotted values in `figures/event_study_doge_trading_activity_estimates.csv`. Run after `analyze_crypto_event_study.py`.

`anaysis/hourly_tradecount_regression.ipynb` writes the paper figure `figures/hourly_doge_tweet_event_time_2021.*` (Dogecoin trade counts around 2021 Dogecoin-tweet hours) when run.
- `analyze_minute_windows.py` — downloads minute archives and builds the 5–60-minute tweet-price file.
- `analyze_crypto_event_matches.py` — matches isolated crypto-mention events to same-day non-crypto tweet events.
- `analyze_crypto_event_study.py` — downloads daily minute candles and calculates matched pre/post event estimates.

## `daily_tweets_crypto.csv` columns

| Column | Meaning and calculation |
|---|---|
| `date_utc` | UTC calendar day for the hourly price candles. There is one row for each day with at least one candle for both coins. |
| `tweet_count` | Number of archived tweet rows posted on that UTC calendar date. Includes all posts, not only crypto-related posts; replies and retweets are included if present in the archive. |
| `btc_open_usdt` | Open price from the first available BTC/USDT hourly candle of that day. |
| `btc_avg_hourly_close_usdt` | Arithmetic mean of the available BTC hourly candle closing prices for that day. This is not a trade-level or minute-level average. |
| `btc_close_usdt` | Close price from the last available BTC/USDT hourly candle of that day. |
| `btc_hours_available` | Number of BTC hourly candles included in that day's summary. A complete day has 24; partial days have fewer. |
| `doge_open_usdt` | Open price from the first available DOGE/USDT hourly candle of that day. |
| `doge_avg_hourly_close_usdt` | Arithmetic mean of the available DOGE hourly candle closing prices for that day. |
| `doge_close_usdt` | Close price from the last available DOGE/USDT hourly candle of that day. |
| `doge_hours_available` | Number of DOGE hourly candles included in that day's summary. A complete day has 24; partial days have fewer. |

## `tweet_hourly_price_changes.csv` columns

| Column | Meaning and calculation |
|---|---|
| `tweet_id` | Tweet ID from the source archive's `Id` column. |
| `tweet_time_utc` | Tweet timestamp parsed from the archive's UTC `Date` column. |
| `tweet_text` | Tweet contents from the archive's `Text` column. |
| `tweet_url` | Tweet URL from the archive's `Url` column. |
| `price_start_observation_utc` | First hourly candle-close time at or after the tweet timestamp. |
| `price_end_observation_utc` | First hourly candle-close time at or after tweet time plus one hour. It is one hour after the start observation. |
| `btc_price_start_usdt` | BTC/USDT hourly close at the start observation. |
| `btc_price_end_usdt` | BTC/USDT hourly close at the end observation. |
| `btc_change_usdt` | BTC end price minus BTC start price, in USDT. |
| `btc_change_pct` | BTC percent change: `(end price / start price - 1) * 100`. |
| `doge_price_start_usdt` | DOGE/USDT hourly close at the start observation. |
| `doge_price_end_usdt` | DOGE/USDT hourly close at the end observation. |
| `doge_change_usdt` | DOGE end price minus DOGE start price, in USDT. |
| `doge_change_pct` | DOGE percent change: `(end price / start price - 1) * 100`. |
| `coin_indicator` | `0` neither, `1` Bitcoin only, `2` Dogecoin only, `3` both. It recognizes `bitcoin`/`dogecoin` text plus common `$BTC`, `BTCUSDT`, `$DOGE`, `DOGEUSDT`, and `doge coin` variants. The rules are in `coin_detection.py`. |
| `sentiment_label` | VADER label for the full tweet: `positive` if the compound score is at least 0.05, `negative` if at most -0.05, and `neutral` otherwise. |
| `crypto_sentiment_label` | VADER label for the full tweet when it matches the crypto keyword screen: `positive`, `negative`, or `neutral`. `not_crypto_related` means no supported crypto keyword or coin name/ticker was found; it is distinct from `neutral`. |

The hourly price table estimates the move because it does not have minute-by-minute prices. For example, a tweet at 10:37 UTC uses closes at 11:00 and 12:00 UTC. A row is included only when both coins have both required price observations. These measurements show price movements around tweet times; they do not establish that a tweet caused the movement.

## Minute-window outputs

`tweet_minute_price_changes.csv` retains one row per tweet and adds minute-candle prices and percent changes for 5, 15, 30, and 60-minute horizons. It is built by `analyze_minute_windows.py` from Binance's public monthly Spot 1-minute Kline archives. The script downloads only the archives needed for the tweet date range and processes them in memory; raw minute archives are not committed.

| Column pattern | Meaning and calculation |
|---|---|
| `btc_start_candle_open_utc`, `doge_start_candle_open_utc` | UTC open time of the last fully closed 1-minute candle before the tweet. |
| `btc_price_start_usdt`, `doge_price_start_usdt` | Close of that last fully closed candle, used as the baseline price. |
| `{btc,doge}_candle_open_{5,15,30,60}m_utc` | UTC open time of the candle used at the requested horizon. The close of this candle is sampled at the same minute offset as the baseline. |
| `{btc,doge}_price_{5,15,30,60}m_usdt` | Close of the minute candle at that horizon, in USDT. |
| `{btc,doge}_change_{5,15,30,60}m_pct` | Percent change from the baseline close to the horizon close: `(horizon price / start price - 1) * 100`. |

For example, a tweet at 10:37:24 UTC uses the last completed minute candle before 10:37:24 as its baseline. The 5-minute measurement ends at the close of the candle aligned 5 minutes later; all horizons use matching start/end minute offsets. Binance Spot archive timestamps are milliseconds through 2024 and microseconds from January 2025; the script normalizes both formats to UTC. If the exact baseline or horizon minute is missing, the actual earlier candle time remains visible, but the affected price and return are left blank and excluded from the summary. In this data, three tweets have missing baseline minutes and two more have missing 5- and 60-minute endpoints.

`minute_window_correlation_summary.csv` calculates correlations after grouping tweets that use the same start and end candle pair, so one market move is not counted repeatedly just because several tweets share it. Its scopes are `all_tweets`, `crypto_related_tweets`, `bitcoin_mentioned_tweets`, and `dogecoin_mentioned_tweets`. The direct-coin scopes use `coin_indicator` for inclusion and the full-tweet VADER score. The summary also gives mean returns by positive/neutral/negative average sentiment per unique window, Welch test p-values comparing positive and negative windows, and Benjamini–Hochberg adjusted q-values across the 32 horizon/asset/scope combinations for each test family. Some windows overlap in clock time, so inferential statistics should be treated as exploratory. Results are associations, not causal effects.

`figures/strongest_raw_subgroup_correlation.svg` plots the largest raw Pearson result: Bitcoin-mention tweets' full-text VADER score against the next 5-minute DOGE return, grouped to 55 unique price windows. The observed correlation is 0.294 (raw p = 0.029), but its Benjamini–Hochberg adjusted q-value is 0.836, so it is not statistically significant after accounting for the 32 comparisons. `figures/general_short_window_correlations.svg` compares BTC and DOGE correlations for all tweets and crypto-related tweets over 5, 15, 30, and 60 minutes; those general correlations are close to zero. Both figures are descriptive and do not establish causation. Rebuild them with `python data/plot_correlation_figures.py`; the script uses only Python's standard library.

### H1 2021 coin-mention correlation figures

`figures/h1_2021_doge_tweet_correlation.pdf` and `figures/h1_2021_btc_tweet_correlation.pdf` are the paper-ready vector figures. Each also has an SVG vector export and a 600-dpi PNG. `figures/h1_2021_coin_tweet_correlations.csv` contains the plotted estimates. The figures compare each unique coin-price window containing a matching coin mention with windows for other Musk tweets on the same date. They show date-conditioned point-biserial correlations between a binary mention indicator and subsequent returns for that coin. Repeated tweets in the same price window are collapsed so one market return is not repeated.

The DOGE estimation sample is 270 unique windows on 27 dates (44 DOGE-mention and 226 other-tweet windows). Of 46 DOGE-mention windows in H1 2021, two fall on DOGE-only dates and cannot contribute to a within-date correlation. The BTC sample includes all 21 BTC-mention windows: 180 unique windows on 16 dates (21 BTC-mention and 159 other-tweet windows). Two-sided permutation tests shuffle each coin's mention indicator among windows within each date (20,000 draws); Benjamini–Hochberg q-values adjust all eight coin × horizon comparisons. DOGE: r = 0.454 (q = 0.0002) at 5 minutes, r = 0.302 (q = 0.0002) at 15 minutes, r = 0.165 (q = 0.0181) at 30 minutes, and r = 0.074 (q = 0.3217) at 60 minutes. BTC: r = 0.163 (q = 0.1459) at 5 minutes, r = 0.083 (q = 0.5202) at 15 minutes, r = 0.064 (q = 0.5847) at 30 minutes, and r = 0.006 (q = 0.9509) at 60 minutes.

These are associations, not causal estimates. H1 2021 was selected after observing the 2021 price spike; the reported q-values adjust for the eight coin × horizon checks but not for selecting the period. Rebuild both figures and their summary table with `python data/plot_h1_2021_coin_correlations.py` after installing the dependencies in `requirements.txt`.

### H1 2021 matched DOGE tweet event study

`figures/h1_2021_doge_matched_event_study.pdf` plots an exploratory difference-in-differences estimate for DOGE-mention tweets during January–June 2021. The sample is restricted to isolated crypto tweet events that also match the project's DOGE keyword rules, with same-day non-crypto tweet controls at least 60 minutes earlier. The primary comparison is `(DOGE-tweet post return − DOGE-tweet pre return) − (control post return − control pre return)`, using equal-length 5-, 15-, 30-, or 60-minute windows and exact Binance 1-minute candles. Event dates receive equal weight. The plot gives a two-sided 95% t interval across dates; exact sign-flip tests are adjusted over the four horizons using Benjamini–Hochberg. PNG/SVG exports and `figures/h1_2021_doge_event_study_estimates.csv` are alongside the PDF. Rebuild with `python data/plot_h1_2021_doge_event_study.py`.

Only six matched DOGE tweet events across six dates have complete data. The average difference-in-differences estimates are 4.41 percentage points at 5 minutes (95% CI −1.21 to 10.03; q = 0.500), 0.86 at 15 minutes (−3.07 to 4.79; q = 0.844), −0.74 at 30 minutes (−8.35 to 6.87; q = 0.844), and 1.33 at 60 minutes (−10.07 to 12.74; q = 0.844). None of the intervals excludes zero. Interpreting these as causal effects would require assumptions such as comparable parallel price trends absent the DOGE tweet and no spillover from the event to its control; the small, selected observational sample cannot establish those assumptions. H1 2021 was also chosen after the Dogecoin spike was observed.

### All-history DOGE mention correlation figure

`figures/all_time_doge_tweet_correlation.pdf` is the paper-ready vector figure for every available DOGE-price tweet window from July 2019 through November 20, 2026. PNG and SVG exports and `figures/all_time_doge_tweet_correlations.csv` are alongside it. The analysis groups repeated tweets that share the same DOGE start and end price candles into one unique window. For each date with both DOGE-mention and other-tweet windows, it computes a within-date point-biserial correlation between DOGE mention (binary) and the subsequent DOGE return. This controls for day-level differences in market conditions.

The estimation sample has 23,933 unique windows on 347 dates: 1,233 DOGE-mention windows and 22,700 other-tweet windows. Two additional DOGE-mention windows occur on dates without any same-day non-DOGE comparison, so they cannot contribute to this within-date estimate. Two-sided permutation tests shuffle mention labels within each date (20,000 draws); Benjamini–Hochberg q-values adjust the four return horizons. The estimates are r = 0.086 (q = 0.0001) at 5 minutes, r = 0.050 (q = 0.0001) at 15 minutes, r = 0.028 (q = 0.0004) at 30 minutes, and r = 0.004 (q = 0.6151) at 60 minutes. Although the first three are statistically distinguishable from zero under this procedure, their magnitudes are small. These are correlations, not causal effects. Rebuild the figure and estimates with `python data/plot_all_time_doge_correlations.py`.

The direct DOGE-mention subset (1,272 tweets; 1,235 unique windows) had sentiment correlations with DOGE returns of 0.027, 0.021, 0.002, and 0.003 at 5, 15, 30, and 60 minutes. One raw result in the BTC-mention subset was larger (sentiment vs. DOGE 5-minute return, `r` = 0.294, `p` = 0.029; 55 unique windows), but its adjusted `q` = 0.836 across the 32 checks. It is not reliable evidence of a relationship.

## Matched crypto event comparison

`analyze_crypto_event_matches.py` is a second, exploratory comparison. It keeps the first tweet after at least 60 minutes without another Musk tweet, then matches each crypto-related event one-to-one to the nearest non-crypto event on the same UTC date, at least 60 minutes away. `same_day_nearest` may match to a control before or after the crypto tweet. `same_day_control_before_tweet` is the stricter sensitivity check that only uses controls occurring earlier. Matching without replacement controls for same-day conditions and avoids reusing a control event.

`crypto_event_match_summary.csv` reports three paired measures: signed DOGE returns, absolute DOGE returns, and DOGE return minus BTC return. In the post-only comparison, the nearest same-day match suggested larger DOGE moves at 5 and 15 minutes, but that result does not establish that the tweet preceded a change in the price process. The control-before-tweet sample had 82 pairs across 77 dates and did not retain statistical significance after adjustment.

`crypto_event_matched_windows.csv` contains each crypto tweet, its control tweet, their time gap, labels, and BTC/DOGE returns at all four horizons. `match_type` identifies the matching variant; `control_before_crypto_tweet` is 1 when the control occurred first and 0 when it occurred afterward.

## Formal pre/post event study

`analyze_crypto_event_study.py` uses daily Binance 1-minute archives to calculate equal-length returns before and after each crypto tweet and its matched control. For each 5-, 15-, 30-, and 60-minute horizon, it computes a difference-in-differences: `(crypto post return - crypto pre return) - (control post return - control pre return)`. The primary `same_day_control_before_tweet` sample uses controls posted before the crypto tweet, reducing the risk that the control period was itself affected by the crypto tweet. `same_day_nearest` is a secondary comparison and can include controls after the crypto tweet.

`crypto_event_prepost_pairs.csv` contains the event and control candle times and returns, with column patterns `{crypto,control}_{btc,doge}_{pre,post}_return_pct_{5,15,30,60}m`. `did_doge_directional_{5,15,30,60}m_pp` is the pre/post difference-in-differences for signed DOGE return; `did_doge_volatility_{5,15,30,60}m_pp` applies it to absolute DOGE returns; `did_doge_minus_btc_{5,15,30,60}m_pp` applies it to DOGE returns minus BTC returns. A row is usable only when exact minute candles exist for every price in its calculation. `crypto_event_prepost_summary.csv` reports pair counts, event-date counts, effect estimates, Wilcoxon tests after averaging by date, and Benjamini–Hochberg q-values across the 12 outcome/horizon combinations for each period and matching method.

In the primary prior-control design, 82 pairs across 77 dates showed no statistically significant pre/post effect after multiple-test adjustment. The period checks were also inconclusive: 2021 had 20 pairs across 19 dates, and December 2024–January 2025 had 8 pairs across 8 dates. In the secondary nearest-control design, nominal differences did not survive adjustment. The earlier post-only comparison therefore does not establish a robust tweet-related DOGE effect. This observational analysis cannot prove causality.

### Trading activity (volume and trade count)

The same script also measures trading activity in the same minute candles each pre and post return spans: the pre window is the `h` fully closed minutes ending at the baseline candle, and the post window is the next `h` minutes, starting with the minute containing the tweet. Values come from the Binance 1-minute archives' quote-asset volume (USDT) and number-of-trades columns. A window is used only when all `h` minute candles exist.

For each tweet, coin, and horizon, the outcome is `log(post total / pre total)`; the pair outcome is the crypto tweet's log ratio minus its control's. A value of `0.69` means activity grew about twice as much (`e^0.69 ≈ 2`) after the crypto tweet as after the control. `crypto_event_prepost_pairs.csv` appends `{crypto,control}_{btc,doge}_{pre,post}_{volume_usdt,trades}_{5,15,30,60}m`, the per-tweet `{crypto,control}_{btc,doge}_{volume,trades}_log_ratio_{h}m`, and `did_{btc,doge}_{volume,trades}_log_ratio_{h}m`. These columns follow the existing price columns, which are unchanged.

`crypto_event_prepost_activity_summary.csv` has the same layout as the price summary, with `_log` in place of `_pp` in the difference column names. Its Benjamini–Hochberg q-values are computed over its own 16 coin × measure × horizon tests per period and matching method, so the price summary's q-values are unaffected. Events are the same crypto-keyword matches as the price analysis, so most events from late 2024 onward match on "DOGE" in the government-department sense or through @handles.

The latest pulled CSV had two unnamed pandas index columns (` ` and `Unnamed: 0`). They were row-number artifacts, not analytical variables; they have been removed from the updated main file and the sentiment output.

## Coin indicator audit

Spencer's original helper calculated the numeric mapping correctly on all 103,055 rows. Its text check only searched for the strings `bitcoin` and `dogecoin`, so BTC/DOGE tickers and shorter Doge spellings were missed. The expanded rules retain those original matches and add common ticker and spelling variants. They reclassify 1,134 rows. The audit report records the updated counts: 101,734 neither, 49 Bitcoin only, 1,266 Dogecoin only, and 6 both.

### `coin_indicator_audit.csv` columns

| Column | Meaning |
|---|---|
| `metric` | Name of the audit measure. |
| `value` | Count for that measure. |
| `details` | Rule or category being described. |

The current audit confirms all 103,055 rows match the expanded rules; 1,134 texts also match a ticker or spelling variant that the original helper missed.

## Sentiment outputs

`tweet_sentiment_analysis.csv` keeps the latest tweet-price columns (dropping the two pandas index artifact columns `Unnamed: 0` and the blank column) and appends:

| Column | Meaning |
|---|---|
| `sentiment_compound` | VADER compound score for the full tweet, from -1 (most negative) to +1 (most positive). |
| `sentiment_positive` | VADER positive score from 0 to 1. |
| `sentiment_neutral` | VADER neutral score from 0 to 1. |
| `sentiment_negative` | VADER negative score from 0 to 1. |
| `sentiment_label` | `positive` when compound >= 0.05, `negative` when <= -0.05, and `neutral` otherwise. |
| `doge_related` | `1` when the tweet text matches the expanded Dogecoin rules in `coin_detection.py`; otherwise `0`. This currently matches 1,272 rows. |
| `doge_sentiment_compound` | Full-tweet compound score for a DOGE-related tweet; blank otherwise. |
| `doge_sentiment_label` | Full-tweet label for a DOGE-related tweet; `not_doge_related` otherwise. |
| `crypto_sentiment_compound` | Full-tweet VADER compound score for a tweet matching the crypto keyword screen; blank for `not_crypto_related` tweets. |
| `crypto_sentiment_label` | Same crypto-specific relevance-gated label as the main CSV: `positive`, `negative`, `neutral`, or `not_crypto_related`. |

The crypto keyword screen is defined in `coin_detection.py`. It recognizes general terms such as crypto, cryptocurrency, blockchain, Web3, DeFi, NFTs, altcoins, and stablecoins; major coin names; BTC/DOGE tickers; and selected other tickers when dollar-prefixed or followed by a quote currency. It is a practical text filter, so slang, indirect references, and unlisted assets can be missed, and some matches may be unrelated uses of a ticker. A crypto match only establishes that the tweet appears crypto-related; VADER scores the whole tweet and does not isolate the sentiment aimed at crypto. For DOGE-related rows, the same full-tweet score is used rather than a score targeted specifically at Dogecoin. Treat these as initial automated labels, especially for sarcasm, slang, and passing mentions.

`sentiment_summary.csv` has rows for `all_tweets`, `doge_mentioned_tweets`, and `crypto_mentioned_tweets`. `tweet_count` is the denominator. Each class has a count and a percentage of that scope's tweets. `neutral` in the crypto scope means a crypto-related tweet received a neutral VADER score; tweets outside the crypto scope are excluded from that row and labeled `not_crypto_related` in the tweet-level CSVs.

## Sources

- Tweet archive: https://github.com/cmj/elontweets/blob/main/elonmusk-all-tweets.csv
- Original hourly price archive: https://github.com/nktcodes/Crypto-Hourly-Data
- Binance public Kline API: https://developers.binance.com/docs/binance-spot-api-docs/rest-api/market-data-endpoints#klinecandlestick-data
- Binance public Spot minute archive and timestamp format notes: https://github.com/binance/binance-public-data

## Rebuild

To refresh prices and rebuild both CSVs from the project root:

```powershell
.venv\Scripts\python.exe data\update_prices.py
.venv\Scripts\python.exe data\build_datasets.py
```

To rebuild from the currently saved raw data without network access, run only `build_datasets.py`.

To score the currently saved tweet-price dataset, install the pinned dependencies from `requirements.txt`, then run:

```powershell
python data\analyze_sentiment.py
```

To refresh the short-horizon tweet-price analysis (requires internet access to Binance Public Data), run:

```powershell
python data\analyze_minute_windows.py
```

To rebuild the same-day matched event comparison from the saved minute-window file, run:

```powershell
python data\analyze_crypto_event_matches.py
```

To rebuild the formal pre/post event study from the matched event file (requires internet access to Binance Public Data), run:

```powershell
python data\analyze_crypto_event_study.py
```

The audit script can be run with `python data\audit_coin_indicator.py`. The sentiment script also refreshes `coin_indicator`, appends `sentiment_label` to the main tweet-price CSV, and rebuilds the detailed sentiment and summary outputs. It writes CSVs without pandas row-index artifacts.
