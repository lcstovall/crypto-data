# Vol3Doge

Data analytics project examining Elon Musk's tweets alongside Bitcoin and Dogecoin price movements. The project includes the raw downloaded data, two processed CSV datasets, and scripts to rebuild and refresh them.

See [`data/README.md`](data/README.md) for the complete column dictionary, calculations, sources, coverage notes, and rebuild instructions.

## Main outputs

- [`data/processed/daily_tweets_crypto.csv`](data/processed/daily_tweets_crypto.csv): 2,696 UTC daily rows from July 5, 2019 through the partial day on November 20, 2026.
- [`data/processed/tweet_hourly_price_changes.csv`](data/processed/tweet_hourly_price_changes.csv): 103,055 tweet rows with complete BTC and DOGE hourly price observations.
- [`data/processed/tweet_sentiment_analysis.csv`](data/processed/tweet_sentiment_analysis.csv): tweet-level VADER scores, overall sentiment labels, and sentiment labels for DOGE-mention tweets.
- [`data/processed/sentiment_summary.csv`](data/processed/sentiment_summary.csv): positive, neutral, and negative counts and percentages for all tweets and DOGE-mention tweets.

In this first automated pass, VADER labels 46.38% of all tweets positive, 36.05% neutral, and 17.57% negative. Among 1,162 tweets matching DOGE terms, it labels 46.73% positive, 21.51% neutral, and 31.76% negative. These are broad lexicon-based labels; DOGE sentiment reuses each matching tweet's full-text score and does not isolate sentiment aimed specifically at Dogecoin.

The price archive is through the latest completed hourly candle included in the raw files. The per-tweet price results are descriptive event-window changes, not causal estimates.
