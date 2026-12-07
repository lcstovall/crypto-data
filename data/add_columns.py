"""Refresh the coin_indicator column in the tweet-price CSV."""

from pathlib import Path

import csv

from coin_detection import coin_indicator


DATA_FILE = Path(__file__).resolve().parent / "processed" / "tweet_hourly_price_changes.csv"


def add_coin_indicator():
    with DATA_FILE.open("r", newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        fields = list(reader.fieldnames or [])
        rows = list(reader)
    if "coin_indicator" not in fields:
        fields.append("coin_indicator")
    for row in rows:
        row["coin_indicator"] = str(coin_indicator(row.get("tweet_text") or ""))

    temp_file = DATA_FILE.with_suffix(DATA_FILE.suffix + ".tmp")
    with temp_file.open("w", newline="", encoding="utf-8") as target:
        writer = csv.DictWriter(target, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    temp_file.replace(DATA_FILE)

if __name__ == '__main__':
    add_coin_indicator()
