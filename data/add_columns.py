"""Refresh the coin_indicator column in the tweet-price CSV and add daily
coin-mention counts to the daily CSV.

Note: build_datasets.py rewrites both processed CSVs without these columns,
so rerun this script after rebuilding the datasets.
"""

from collections import Counter
from pathlib import Path

import csv

from build_datasets import parse_tweet_time
from coin_detection import coin_indicator, mention_flags


ROOT = Path(__file__).resolve().parent
DATA_FILE = ROOT / "processed" / "tweet_hourly_price_changes.csv"
DAILY_FILE = ROOT / "processed" / "daily_tweets_crypto.csv"
RAW_TWEETS = ROOT / "raw" / "elonmusk-all-tweets.csv"


def _rewrite(path, fields, rows):
    temp_file = path.with_suffix(path.suffix + ".tmp")
    with temp_file.open("w", newline="", encoding="utf-8") as target:
        writer = csv.DictWriter(target, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    temp_file.replace(path)


def add_coin_indicator():
    with DATA_FILE.open("r", newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        fields = list(reader.fieldnames or [])
        rows = list(reader)
    if "coin_indicator" not in fields:
        fields.append("coin_indicator")
    for row in rows:
        row["coin_indicator"] = str(coin_indicator(row.get("tweet_text") or ""))
    _rewrite(DATA_FILE, fields, rows)


def add_daily_mention_counts():
    """Add bitcoin_mention_count and dogecoin_mention_count to the daily CSV.

    Counts come from the raw tweet archive (same source as tweet_count) using
    the same keyword rules as coin_indicator: a tweet with indicator 1 or 3
    mentions Bitcoin, and one with indicator 2 or 3 mentions Dogecoin.
    """
    btc_by_day = Counter()
    doge_by_day = Counter()
    with RAW_TWEETS.open("r", newline="", encoding="utf-8-sig") as f:
        for tweet in csv.DictReader(f):
            day = parse_tweet_time(tweet["Date"]).date().isoformat()
            bitcoin, dogecoin = mention_flags(tweet.get("Text") or "")
            btc_by_day[day] += int(bitcoin)
            doge_by_day[day] += int(dogecoin)

    with DAILY_FILE.open("r", newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        fields = list(reader.fieldnames or [])
        rows = list(reader)
    for col in ("bitcoin_mention_count", "dogecoin_mention_count"):
        if col not in fields:
            fields.append(col)
    for row in rows:
        row["bitcoin_mention_count"] = str(btc_by_day[row["date_utc"]])
        row["dogecoin_mention_count"] = str(doge_by_day[row["date_utc"]])
    _rewrite(DAILY_FILE, fields, rows)


if __name__ == '__main__':
    add_coin_indicator()
    add_daily_mention_counts()
