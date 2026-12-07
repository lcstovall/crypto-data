#!/usr/bin/env python3
"""Add VADER tweet sentiment labels and a compact summary to the analysis data."""

import csv
import re
from collections import Counter
from pathlib import Path

from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer


DATA_DIR = Path(__file__).resolve().parent
INPUT = DATA_DIR / "processed" / "tweet_hourly_price_changes.csv"
OUTPUT = DATA_DIR / "processed" / "tweet_sentiment_analysis.csv"
SUMMARY = DATA_DIR / "processed" / "sentiment_summary.csv"

# Match DOGE, $DOGE, Dogecoin, and the two-word spelling "Doge coin".
DOGE_PATTERN = re.compile(r"(?<![A-Za-z0-9_])(?:\$DOGE|DOGECOIN|DOGE|DOGE[ -]+COIN)(?![A-Za-z0-9_])", re.IGNORECASE)
INDEX_COLUMNS = {"", "Unnamed: 0"}


def label(compound):
    if compound >= 0.05:
        return "positive"
    if compound <= -0.05:
        return "negative"
    return "neutral"


def main():
    analyzer = SentimentIntensityAnalyzer()
    with INPUT.open("r", newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        source_fields = [field for field in (reader.fieldnames or []) if field not in INDEX_COLUMNS]
        rows = list(reader)

    added_fields = [
        "sentiment_compound", "sentiment_positive", "sentiment_neutral",
        "sentiment_negative", "sentiment_label", "doge_related",
        "doge_sentiment_compound", "doge_sentiment_label",
    ]
    fields = source_fields + added_fields
    all_counts = Counter()
    doge_counts = Counter()
    doge_tweets = 0

    with OUTPUT.open("w", newline="", encoding="utf-8") as target:
        writer = csv.DictWriter(target, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            text = row.get("tweet_text") or ""
            scores = analyzer.polarity_scores(text)
            overall_label = label(scores["compound"])
            all_counts[overall_label] += 1
            is_doge_related = bool(DOGE_PATTERN.search(text))

            row["sentiment_compound"] = f"{scores['compound']:.6f}"
            row["sentiment_positive"] = f"{scores['pos']:.6f}"
            row["sentiment_neutral"] = f"{scores['neu']:.6f}"
            row["sentiment_negative"] = f"{scores['neg']:.6f}"
            row["sentiment_label"] = overall_label
            row["doge_related"] = "1" if is_doge_related else "0"

            if is_doge_related:
                doge_tweets += 1
                doge_counts[overall_label] += 1
                row["doge_sentiment_compound"] = f"{scores['compound']:.6f}"
                row["doge_sentiment_label"] = overall_label
            else:
                row["doge_sentiment_compound"] = ""
                row["doge_sentiment_label"] = "not_doge_related"
            writer.writerow(row)

    summary_fields = [
        "scope", "tweet_count", "positive_count", "positive_pct",
        "neutral_count", "neutral_pct", "negative_count", "negative_pct",
    ]
    with SUMMARY.open("w", newline="", encoding="utf-8") as target:
        writer = csv.DictWriter(target, fieldnames=summary_fields)
        writer.writeheader()
        for scope, counts, total in (
            ("all_tweets", all_counts, len(rows)),
            ("doge_mentioned_tweets", doge_counts, doge_tweets),
        ):
            record = {"scope": scope, "tweet_count": total}
            for category in ("positive", "neutral", "negative"):
                count = counts[category]
                pct = 100 * count / total if total else 0
                record[f"{category}_count"] = count
                record[f"{category}_pct"] = f"{pct:.2f}"
            writer.writerow(record)

    print(f"Scored {len(rows):,} tweets; {doge_tweets:,} matched DOGE terms.")
    print(f"Tweet-level results: {OUTPUT}")
    print(f"Summary: {SUMMARY}")


if __name__ == "__main__":
    main()
