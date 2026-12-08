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
- [`data/processed/crypto_event_matched_windows.csv`](data/processed/crypto_event_matched_windows.csv) and [`data/processed/crypto_event_match_summary.csv`](data/processed/crypto_event_match_summary.csv): an exploratory same-day matched comparison of isolated crypto-mention tweets and non-crypto tweet events.
- [`data/processed/coin_indicator_audit.csv`](data/processed/coin_indicator_audit.csv): audit of Spencer's original coin flags and the expanded ticker-aware rules.

VADER labels 46.38% of all tweets positive, 36.05% neutral, and 17.57% negative. Among 1,272 tweets matching DOGE terms, it labels 48.19% positive, 21.70% neutral, and 30.11% negative. These are broad lexicon-based labels; DOGE sentiment reuses each matching tweet's full-text score and does not isolate sentiment aimed specifically at Dogecoin.

`crypto_sentiment_label` uses `not_crypto_related` when no supported crypto keyword, coin name, or ticker is found. For crypto-related tweets, it uses the full-tweet VADER score to assign `positive`, `negative`, or `neutral`. In this column, `neutral` therefore means a crypto-related tweet scored neutral; it does not mean that the tweet had no crypto mention. See [`data/README.md`](data/README.md) for the matching terms and column definitions.

The current keyword screen matches 1,254 of 103,055 tweets: 583 positive (46.49%), 278 neutral (22.17%), and 393 negative (31.34%). Tweets outside this group are labeled `not_crypto_related` in the crypto sentiment column.

The original `coin_indicator` values matched Spencer's helper on all 103,055 rows. That helper only searched for `bitcoin` and `dogecoin`; expanded rules now also recognize common BTC/DOGE tickers and spellings, reclassifying 1,134 rows.

Short-window analysis groups tweets sharing the same price interval before calculating correlations. Correlations between tweet sentiment and subsequent 5–60-minute BTC/DOGE returns are near zero in the current sample. A matched event comparison found larger DOGE moves after isolated crypto-mention tweets than after nearby same-day non-crypto tweet events at 5–15 minutes, but this result weakened under a control-before-tweet sensitivity check. It is a tentative association, not evidence that tweets caused the moves; see the data guide for methods and limitations.

The price archive is through the latest completed hourly candle included in the raw files. The per-tweet price results are descriptive event-window changes, not causal estimates.
