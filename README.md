# Vol3Doge

Data analytics project examining Elon Musk's tweets alongside Bitcoin and Dogecoin price movements. The project includes the raw downloaded data, two processed CSV datasets, and scripts to rebuild and refresh them.

See [`data/README.md`](data/README.md) for the complete column dictionary, calculations, sources, coverage notes, and rebuild instructions.

## Main outputs

- [`data/processed/daily_tweets_crypto.csv`](data/processed/daily_tweets_crypto.csv): 2,696 UTC daily rows from July 5, 2019 through the partial day on November 20, 2026.
- [`data/processed/tweet_hourly_price_changes.csv`](data/processed/tweet_hourly_price_changes.csv): 103,055 tweet rows with complete BTC and DOGE hourly price observations.

The price archive is through the latest completed hourly candle included in the raw files. The per-tweet results are descriptive event-window changes, not causal estimates.
