# Vol3Doge data guide

The processed CSVs compare Elon Musk's archived tweets with hourly Binance spot prices for BTC/USDT and DOGE/USDT. All dates and timestamps are UTC. The current overlap runs from July 5, 2019 through part of November 20, 2026. The final price candle opened at 16:00 UTC and closed at 17:00 UTC; the first and last calendar days are partial.

## Files

- `raw/elonmusk-all-tweets.csv` — tweet archive with IDs, timestamps, text, and URLs.
- `raw/Binance_BTCUSDT.csv`, `raw/Binance_DOGEUSDT.csv` — original hourly OHLCV snapshots through October 19, 2023.
- `raw/Binance_BTCUSDT_2023-10-20_to_latest.csv`, `raw/Binance_DOGEUSDT_2023-10-20_to_latest.csv` — supplemental hourly candles downloaded from Binance's public spot market-data API.
- `processed/daily_tweets_crypto.csv` — daily post counts and daily BTC/DOGE price summaries.
- `processed/tweet_hourly_price_changes.csv` — tweet text and an estimated one-hour BTC/DOGE price movement around each post.
- `processed/tweet_sentiment_analysis.csv` — tweet-level VADER scores and overall / DOGE-mention sentiment labels.
- `processed/sentiment_summary.csv` — positive, neutral, and negative counts and percentages for all tweets and DOGE-mention tweets.
- `build_datasets.py` — rebuilds processed tables from the saved raw files without network access.
- `update_prices.py` — refreshes hourly candles through the latest completed hour.
- `analyze_sentiment.py` — scores the latest per-tweet CSV and writes the two sentiment outputs.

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
| `coin_indicator` | Keyword flag from the latest project update: `0` neither coin, `1` Bitcoin only, `2` Dogecoin only, `3` both. It checks for the strings `bitcoin` and `dogecoin`; it does not catch every ticker or nickname. |

The hourly price table estimates the move because it does not have minute-by-minute prices. For example, a tweet at 10:37 UTC uses closes at 11:00 and 12:00 UTC. A row is included only when both coins have both required price observations. These measurements show price movements around tweet times; they do not establish that a tweet caused the movement.

The current input CSV also has two unnamed pandas index columns (` ` and `Unnamed: 0`). They are row-number artifacts, not analytical variables, and are omitted from `tweet_sentiment_analysis.csv`.

## Sentiment outputs

`tweet_sentiment_analysis.csv` keeps the latest tweet-price columns (dropping the two pandas index artifact columns `Unnamed: 0` and the blank column) and appends:

| Column | Meaning |
|---|---|
| `sentiment_compound` | VADER compound score for the full tweet, from -1 (most negative) to +1 (most positive). |
| `sentiment_positive` | VADER positive score from 0 to 1. |
| `sentiment_neutral` | VADER neutral score from 0 to 1. |
| `sentiment_negative` | VADER negative score from 0 to 1. |
| `sentiment_label` | `positive` when compound >= 0.05, `negative` when <= -0.05, and `neutral` otherwise. |
| `doge_related` | `1` when the tweet text contains `doge`, `$DOGE`, `dogecoin`, or `doge coin`, case-insensitively; otherwise `0`. |
| `doge_sentiment_compound` | Full-tweet compound score for a DOGE-related tweet; blank otherwise. |
| `doge_sentiment_label` | Full-tweet label for a DOGE-related tweet; `not_doge_related` otherwise. |

VADER is a rule-based lexicon method suited to short, social-media text. For DOGE-related rows, the same full-tweet score is used; it does not isolate sentiment directed specifically at Dogecoin. Treat both outputs as an initial automated pass, especially for sarcasm, slang, and tweets that mention DOGE in passing.

`sentiment_summary.csv` has one row for `all_tweets` and one for `doge_mentioned_tweets`. `tweet_count` is the denominator. Each class has a count and a percentage of that scope's tweets.

## Sources

- Tweet archive: https://github.com/cmj/elontweets/blob/main/elonmusk-all-tweets.csv
- Original hourly price archive: https://github.com/nktcodes/Crypto-Hourly-Data
- Binance public Kline API: https://developers.binance.com/docs/binance-spot-api-docs/rest-api/market-data-endpoints#klinecandlestick-data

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
