# Vol3Doge

Data analytics project examining Elon Musk's tweets alongside Bitcoin and Dogecoin price movements. The project includes the raw downloaded data, processed price and sentiment CSVs, and scripts to rebuild and refresh them.

See [`data/README.md`](data/README.md) for the complete column dictionary, calculations, sources, coverage notes, and rebuild instructions.

## Main outputs

- [`data/processed/daily_tweets_crypto.csv`](data/processed/daily_tweets_crypto.csv): 2,696 UTC daily rows from July 5, 2019 through the partial day on November 20, 2026.
- [`data/processed/tweet_hourly_price_changes.csv`](data/processed/tweet_hourly_price_changes.csv): 103,055 tweet rows with complete BTC and DOGE hourly price observations, `coin_indicator`, overall `sentiment_label`, and relevance-gated `crypto_sentiment_label`.
- [`data/processed/tweet_sentiment_analysis.csv`](data/processed/tweet_sentiment_analysis.csv): tweet-level VADER scores and overall, DOGE-mention, and crypto-mention labels.
- [`data/processed/sentiment_summary.csv`](data/processed/sentiment_summary.csv): positive, neutral, and negative counts and percentages for all tweets, DOGE-mention tweets, and crypto-mention tweets.
- [`data/processed/tweet_minute_price_changes.csv`](data/processed/tweet_minute_price_changes.csv): tweet-level BTC/DOGE returns over 5, 15, 30, and 60 minutes using Binance 1-minute candles.
- [`data/processed/minute_window_correlation_summary.csv`](data/processed/minute_window_correlation_summary.csv): sentiment/return correlations and positive-versus-negative return comparisons by horizon.
- [`data/figures/strongest_raw_subgroup_correlation.svg`](data/figures/strongest_raw_subgroup_correlation.svg): scatterplot of the largest raw subgroup result, clearly labeled exploratory and not significant after correction.
- [`data/figures/general_short_window_correlations.svg`](data/figures/general_short_window_correlations.svg): general all-tweets and crypto-related correlations for BTC and DOGE at 5–60 minutes.
- [`data/figures/h1_2021_doge_tweet_correlation.pdf`](data/figures/h1_2021_doge_tweet_correlation.pdf) and [`data/figures/h1_2021_btc_tweet_correlation.pdf`](data/figures/h1_2021_btc_tweet_correlation.pdf): publication-ready vector figures comparing coin-mention tweet windows with the same coin's subsequent returns in H1 2021. PNG/SVG exports and the shared estimates table are beside them.
- [`data/figures/all_time_doge_tweet_correlation.pdf`](data/figures/all_time_doge_tweet_correlation.pdf): all-history DOGE-mention tweet windows versus subsequent DOGE returns, July 2019–November 2026. PNG/SVG exports and estimates table are beside it.
- [`data/figures/h1_2021_doge_matched_event_study.pdf`](data/figures/h1_2021_doge_matched_event_study.pdf): exploratory matched pre/post estimate for DOGE-mention tweets in H1 2021, with confidence intervals and multiple-test adjusted p-values.
- [`data/processed/crypto_event_matched_windows.csv`](data/processed/crypto_event_matched_windows.csv) and [`data/processed/crypto_event_match_summary.csv`](data/processed/crypto_event_match_summary.csv): an exploratory same-day matched comparison of isolated crypto-mention tweets and non-crypto tweet events.
- [`data/processed/crypto_event_prepost_pairs.csv`](data/processed/crypto_event_prepost_pairs.csv) and [`data/processed/crypto_event_prepost_summary.csv`](data/processed/crypto_event_prepost_summary.csv): formal matched pre/post estimates for the full sample, 2021, and Dec 2024–Jan 2025.
- [`data/processed/coin_indicator_audit.csv`](data/processed/coin_indicator_audit.csv): audit of Spencer's original coin flags and the expanded ticker-aware rules.

VADER labels 46.38% of all tweets positive, 36.05% neutral, and 17.57% negative. Among 1,272 tweets matching DOGE terms, it labels 48.19% positive, 21.70% neutral, and 30.11% negative. These are broad lexicon-based labels; DOGE sentiment reuses each matching tweet's full-text score and does not isolate sentiment aimed specifically at Dogecoin.

`crypto_sentiment_label` uses `not_crypto_related` when no supported crypto keyword, coin name, or ticker is found. For crypto-related tweets, it uses the full-tweet VADER score to assign `positive`, `negative`, or `neutral`. In this column, `neutral` therefore means a crypto-related tweet scored neutral; it does not mean that the tweet had no crypto mention. See [`data/README.md`](data/README.md) for the matching terms and column definitions.

The current keyword screen matches 1,254 of 103,055 tweets: 583 positive (46.49%), 278 neutral (22.17%), and 393 negative (31.34%). Tweets outside this group are labeled `not_crypto_related` in the crypto sentiment column.

The original `coin_indicator` values matched Spencer's helper on all 103,055 rows. That helper only searched for `bitcoin` and `dogecoin`; expanded rules now also recognize common BTC/DOGE tickers and spellings, reclassifying 1,134 rows.

Short-window sentiment correlations are near zero. A post-only same-day matched comparison initially suggested larger DOGE moves after crypto-mention tweets, but a formal pre/post comparison using prior same-day controls found no statistically significant effect after correction, including in the 2021 and Dec 2024–Jan 2025 slices. The project therefore does not establish a robust tweet-related price effect; see the data guide for the full method and limitations.

The largest raw short-window Pearson correlation is between full-tweet VADER sentiment for Bitcoin-mention tweets and the next 5-minute DOGE return (r = 0.294, n = 55 unique price windows, raw p = 0.029). It does not survive the Benjamini–Hochberg adjustment across 32 comparisons (q = 0.836), so it is exploratory rather than evidence of a reliable effect. See the two figures in [`data/figures`](data/figures) and regenerate them with `python data/plot_correlation_figures.py`.

For the selected H1 2021 period, date-conditioned point-biserial analyses compare DOGE- and BTC-mention tweet windows with other Musk-tweet windows on the same dates. DOGE shows a positive short-horizon association, strongest at five minutes (r = 0.454, BH q = 0.0002 across all eight coin × horizon checks). BTC's largest association is smaller and not significant after correction (5 minutes: r = 0.163, q = 0.1459). This period was selected after observing the 2021 spike, so these results are exploratory and do not establish causation.

Across the full tweet archive, DOGE-mention windows have small positive within-date associations with subsequent DOGE returns at 5, 15, and 30 minutes (r = 0.086, 0.050, and 0.028; BH q = 0.0001, 0.0001, and 0.0004). The 60-minute association is near zero and not significant (r = 0.004, q = 0.6151). These full-history estimates use 23,933 unique price windows over 347 dates, including 1,233 DOGE-mention windows; two additional mention windows fall on dates without a same-day non-DOGE comparison. See the all-time figure and its method notes in the data guide.

The price archive is through the latest completed hourly candle included in the raw files. The per-tweet price results are descriptive event-window changes, not causal estimates.
