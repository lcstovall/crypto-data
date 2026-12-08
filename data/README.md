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
- `coin_detection.py` — shared Bitcoin and Dogecoin mention rules.
- `audit_coin_indicator.py` — compares the current indicator with the original and expanded rules.
- `add_columns.py` — updates the `coin_indicator` field without adding an index column.
- `coin_detection.py` — shared ticker-aware Bitcoin and Dogecoin mention rules.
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
| `coin_indicator` | `0` neither, `1` Bitcoin only, `2` Dogecoin only, `3` both. It recognizes `bitcoin`/`dogecoin` text plus common `$BTC`, `BTCUSDT`, `$DOGE`, `DOGEUSDT`, and `doge coin` variants. The rules are in `coin_detection.py`. |
| `sentiment_label` | VADER label for the full tweet: `positive` if the compound score is at least 0.05, `negative` if at most -0.05, and `neutral` otherwise. |
| `crypto_sentiment_label` | VADER label for the full tweet when it matches the crypto keyword screen: `positive`, `negative`, or `neutral`. `not_crypto_related` means no supported crypto keyword or coin name/ticker was found; it is distinct from `neutral`. |

The hourly price table estimates the move because it does not have minute-by-minute prices. For example, a tweet at 10:37 UTC uses closes at 11:00 and 12:00 UTC. A row is included only when both coins have both required price observations. These measurements show price movements around tweet times; they do not establish that a tweet caused the movement.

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

The audit script can be run with `python data\audit_coin_indicator.py`. The sentiment script also refreshes `coin_indicator`, appends `sentiment_label` to the main tweet-price CSV, and rebuilds the detailed sentiment and summary outputs. It writes CSVs without pandas row-index artifacts.
