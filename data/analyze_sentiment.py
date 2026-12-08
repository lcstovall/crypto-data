#!/usr/bin/env python3
"""Add sentiment labels to the main CSV and write detailed sentiment outputs."""

import csv
from collections import Counter
from pathlib import Path

from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

from coin_detection import crypto_mentioned, mention_flags


DATA_DIR = Path(__file__).resolve().parent
INPUT = DATA_DIR / "processed" / "tweet_hourly_price_changes.csv"
OUTPUT = DATA_DIR / "processed" / "tweet_sentiment_analysis.csv"
SUMMARY = DATA_DIR / "processed" / "sentiment_summary.csv"
INDEX_COLUMNS = {"", "Unnamed: 0"}
GENERATED_COLUMNS = {
    "coin_indicator", "sentiment_label", "crypto_sentiment_label",
    "sentiment_compound", "sentiment_positive",
    "sentiment_neutral", "sentiment_negative", "doge_related",
    "doge_sentiment_compound", "doge_sentiment_label", "crypto_sentiment_compound",
}


def label(compound):
    if compound >= 0.05:
        return "positive"
    if compound <= -0.05:
        return "negative"
    return "neutral"


def write_csv(path, fieldnames, rows):
    temp_path = path.with_suffix(path.suffix + ".tmp")
    with temp_path.open("w", newline="", encoding="utf-8") as target:
        writer = csv.DictWriter(target, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    temp_path.replace(path)


def main():
    analyzer = SentimentIntensityAnalyzer()
    with INPUT.open("r", newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        original_fields = reader.fieldnames or []
        source_rows = list(reader)

    base_fields = [
        field for field in original_fields
        if field not in INDEX_COLUMNS and field not in GENERATED_COLUMNS
    ]
    if "tweet_text" not in base_fields:
        raise ValueError("tweet_text column is missing from the input CSV")

    main_fields = base_fields + ["coin_indicator", "sentiment_label", "crypto_sentiment_label"]
    detailed_fields = main_fields + [
        "sentiment_compound", "sentiment_positive", "sentiment_neutral",
        "sentiment_negative", "doge_related", "doge_sentiment_compound",
        "doge_sentiment_label", "crypto_sentiment_compound",
    ]
    main_rows = []
    detailed_rows = []
    all_counts = Counter()
    doge_counts = Counter()
    crypto_counts = Counter()
    legacy_mismatches = 0
    expanded_mismatches = 0
    expanded_text_matches = 0
    doge_tweets = 0
    crypto_tweets = 0

    for source_row in source_rows:
        text = source_row.get("tweet_text") or ""
        old_value = source_row.get("coin_indicator", "")
        legacy_value = int("bitcoin" in text.lower()) + 2 * int("dogecoin" in text.lower())
        if old_value not in ("", None):
            legacy_mismatches += int(int(old_value) != legacy_value)

        bitcoin_mentioned, doge_mentioned = mention_flags(text)
        crypto_related = crypto_mentioned(text)
        updated_coin_indicator = int(bitcoin_mentioned) + 2 * int(doge_mentioned)
        expanded_mismatches += int(old_value not in ("", None) and int(old_value) != updated_coin_indicator)
        expanded_text_matches += int(legacy_value != updated_coin_indicator)
        scores = analyzer.polarity_scores(text)
        overall_label = label(scores["compound"])
        all_counts[overall_label] += 1
        doge_tweets += int(doge_mentioned)
        crypto_tweets += int(crypto_related)
        crypto_label = label(scores["compound"]) if crypto_related else "not_crypto_related"
        if crypto_related:
            crypto_counts[crypto_label] += 1

        row = {field: source_row.get(field, "") for field in base_fields}
        row["coin_indicator"] = str(updated_coin_indicator)
        row["sentiment_label"] = overall_label
        row["crypto_sentiment_label"] = crypto_label
        main_rows.append(row)

        detailed_row = dict(row)
        detailed_row["sentiment_compound"] = f"{scores['compound']:.6f}"
        detailed_row["sentiment_positive"] = f"{scores['pos']:.6f}"
        detailed_row["sentiment_neutral"] = f"{scores['neu']:.6f}"
        detailed_row["sentiment_negative"] = f"{scores['neg']:.6f}"
        detailed_row["doge_related"] = "1" if doge_mentioned else "0"
        if doge_mentioned:
            doge_counts[overall_label] += 1
            detailed_row["doge_sentiment_compound"] = f"{scores['compound']:.6f}"
            detailed_row["doge_sentiment_label"] = overall_label
        else:
            detailed_row["doge_sentiment_compound"] = ""
            detailed_row["doge_sentiment_label"] = "not_doge_related"
        detailed_row["crypto_sentiment_compound"] = (
            f"{scores['compound']:.6f}" if crypto_related else ""
        )
        detailed_rows.append(detailed_row)

    # Update the main table and keep the richer scores in a separate companion CSV.
    write_csv(INPUT, main_fields, main_rows)
    write_csv(OUTPUT, detailed_fields, detailed_rows)

    summary_fields = [
        "scope", "tweet_count", "positive_count", "positive_pct",
        "neutral_count", "neutral_pct", "negative_count", "negative_pct",
    ]
    summary_rows = []
    for scope, counts, total in (
        ("all_tweets", all_counts, len(source_rows)),
        ("doge_mentioned_tweets", doge_counts, doge_tweets),
        ("crypto_mentioned_tweets", crypto_counts, crypto_tweets),
    ):
        record = {"scope": scope, "tweet_count": total}
        for category in ("positive", "neutral", "negative"):
            count = counts[category]
            pct = 100 * count / total if total else 0
            record[f"{category}_count"] = count
            record[f"{category}_pct"] = f"{pct:.2f}"
        summary_rows.append(record)
    write_csv(SUMMARY, summary_fields, summary_rows)

    print(f"Scored {len(source_rows):,} tweets; {doge_tweets:,} matched DOGE-aware rules.")
    print(f"{crypto_tweets:,} tweets matched the crypto-related keyword screen.")
    print(f"Current coin_indicator values matching the original helper: {len(source_rows) - legacy_mismatches:,}.")
    print(f"Current coin_indicator values matching ticker-aware rules: {len(source_rows) - expanded_mismatches:,}.")
    print(f"Tweet texts with additional ticker/spelling matches: {expanded_text_matches:,}.")
    print(f"Updated main data: {INPUT}")
    print(f"Detailed sentiment: {OUTPUT}")
    print(f"Summary: {SUMMARY}")


if __name__ == "__main__":
    main()
