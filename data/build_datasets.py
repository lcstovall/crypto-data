#!/usr/bin/env python3
"""Build daily and per-tweet Musk/crypto analysis tables from downloaded CSVs."""

import csv
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path


ROOT = Path(__file__).resolve().parent
RAW = ROOT / "raw"
OUTPUT = ROOT / "processed"


def parse_tweet_time(value):
    return datetime.strptime(value, "%a %b %d %H:%M:%S UTC %Y")


def parse_hourly(paths):
    """Return de-duplicated hourly rows and a map from close UTC to close price."""
    by_time = {}
    for path in paths:
        if not path.exists():
            continue
        with path.open("r", newline="", encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                candle_start = datetime.fromisoformat(row["Date"])
                row["_dt"] = candle_start
                row["_open"] = float(row["Open"])
                row["_close"] = float(row["Close"])
                by_time[candle_start] = row
    rows = sorted(by_time.values(), key=lambda row: row["_dt"])
    closes = {row["_dt"] + timedelta(hours=1): row["_close"] for row in rows}
    return rows, closes


def write_csv(path, fieldnames, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def fmt(value):
    return format(value, ".12g")


def ceil_hour(value):
    floor = value.replace(minute=0, second=0, microsecond=0)
    return floor if value == floor else floor + timedelta(hours=1)


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)

    btc_rows, btc_close_at = parse_hourly([
        RAW / "Binance_BTCUSDT.csv",
        RAW / "Binance_BTCUSDT_2023-10-20_to_latest.csv",
    ])
    doge_rows, doge_close_at = parse_hourly([
        RAW / "Binance_DOGEUSDT.csv",
        RAW / "Binance_DOGEUSDT_2023-10-20_to_latest.csv",
    ])

    tweet_rows = []
    tweet_count_by_day = Counter()
    with (RAW / "elonmusk-all-tweets.csv").open("r", newline="", encoding="utf-8-sig") as f:
        for tweet in csv.DictReader(f):
            tweet["_dt"] = parse_tweet_time(tweet["Date"])
            tweet_rows.append(tweet)
            tweet_count_by_day[tweet["_dt"].date()] += 1

    # The daily output covers dates for which both coin archives contain candles.
    daily_by_coin = {}
    for coin, rows in (("btc", btc_rows), ("doge", doge_rows)):
        grouped = defaultdict(list)
        for row in rows:
            grouped[row["_dt"].date()].append(row)
        daily_by_coin[coin] = grouped

    shared_days = sorted(set(daily_by_coin["btc"]) & set(daily_by_coin["doge"]))
    daily = []
    for day in shared_days:
        btc = daily_by_coin["btc"][day]
        doge = daily_by_coin["doge"][day]
        daily.append({
            "date_utc": day.isoformat(),
            "tweet_count": tweet_count_by_day[day],
            "btc_open_usdt": fmt(btc[0]["_open"]),
            "btc_avg_hourly_close_usdt": fmt(sum(r["_close"] for r in btc) / len(btc)),
            "btc_close_usdt": fmt(btc[-1]["_close"]),
            "btc_hours_available": len(btc),
            "doge_open_usdt": fmt(doge[0]["_open"]),
            "doge_avg_hourly_close_usdt": fmt(sum(r["_close"] for r in doge) / len(doge)),
            "doge_close_usdt": fmt(doge[-1]["_close"]),
            "doge_hours_available": len(doge),
        })

    daily_fields = [
        "date_utc", "tweet_count",
        "btc_open_usdt", "btc_avg_hourly_close_usdt", "btc_close_usdt", "btc_hours_available",
        "doge_open_usdt", "doge_avg_hourly_close_usdt", "doge_close_usdt", "doge_hours_available",
    ]
    write_csv(OUTPUT / "daily_tweets_crypto.csv", daily_fields, daily)

    # Hourly archives only allow an estimate. For each tweet, use the first hourly
    # close at or after the tweet and the first close at or after tweet + 1 hour.
    tweet_output = []
    for tweet in tweet_rows:
        dt = tweet["_dt"]
        start_close_time = ceil_hour(dt)
        end_close_time = ceil_hour(dt + timedelta(hours=1))
        btc_start = btc_close_at.get(start_close_time)
        btc_end = btc_close_at.get(end_close_time)
        doge_start = doge_close_at.get(start_close_time)
        doge_end = doge_close_at.get(end_close_time)
        if None in (btc_start, btc_end, doge_start, doge_end):
            continue

        tweet_output.append({
            "tweet_id": tweet.get("Id", ""),
            "tweet_time_utc": dt.strftime("%Y-%m-%d %H:%M:%S"),
            "tweet_text": tweet.get("Text", ""),
            "tweet_url": tweet.get("Url", ""),
            "price_start_observation_utc": start_close_time.strftime("%Y-%m-%d %H:%M:%S"),
            "price_end_observation_utc": end_close_time.strftime("%Y-%m-%d %H:%M:%S"),
            "btc_price_start_usdt": fmt(btc_start),
            "btc_price_end_usdt": fmt(btc_end),
            "btc_change_usdt": fmt(btc_end - btc_start),
            "btc_change_pct": fmt((btc_end / btc_start - 1) * 100),
            "doge_price_start_usdt": fmt(doge_start),
            "doge_price_end_usdt": fmt(doge_end),
            "doge_change_usdt": fmt(doge_end - doge_start),
            "doge_change_pct": fmt((doge_end / doge_start - 1) * 100),
        })

    tweet_fields = [
        "tweet_id", "tweet_time_utc", "tweet_text", "tweet_url",
        "price_start_observation_utc", "price_end_observation_utc",
        "btc_price_start_usdt", "btc_price_end_usdt", "btc_change_usdt", "btc_change_pct",
        "doge_price_start_usdt", "doge_price_end_usdt", "doge_change_usdt", "doge_change_pct",
    ]
    write_csv(OUTPUT / "tweet_hourly_price_changes.csv", tweet_fields, tweet_output)

    print(f"Daily rows: {len(daily)} ({daily[0]['date_utc']} through {daily[-1]['date_utc']})")
    print(f"Tweet rows with both one-hour price estimates: {len(tweet_output)}")
    print(f"Outputs: {OUTPUT}")


if __name__ == "__main__":
    main()
