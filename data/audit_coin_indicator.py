"""Compare the existing coin_indicator with Spencer's helper and broader rules."""

import csv
from collections import Counter
from pathlib import Path

from coin_detection import coin_indicator


DATA_DIR = Path(__file__).resolve().parent
INPUT = DATA_DIR / "processed" / "tweet_hourly_price_changes.csv"
OUTPUT = DATA_DIR / "processed" / "coin_indicator_audit.csv"


def main():
    legacy_mismatches = 0
    expanded_mismatches = 0
    text_reclassified = 0
    updated_values = Counter()
    rows_checked = 0
    with INPUT.open("r", newline="", encoding="utf-8-sig") as source:
        for row in csv.DictReader(source):
            text = row.get("tweet_text") or ""
            existing = int(row.get("coin_indicator", 0) or 0)
            original_rule = int("bitcoin" in text.lower()) + 2 * int("dogecoin" in text.lower())
            updated = coin_indicator(text)
            legacy_mismatches += int(existing != original_rule)
            expanded_mismatches += int(existing != updated)
            text_reclassified += int(original_rule != updated)
            updated_values[updated] += 1
            rows_checked += 1

    report = [
        {"metric": "rows_checked", "value": rows_checked,
         "details": "Rows in tweet_hourly_price_changes.csv"},
        {"metric": "current_values_matching_original_helper", "value": rows_checked - legacy_mismatches,
         "details": "Current value matches the original full-name-only helper"},
        {"metric": "current_values_matching_ticker_aware_rules", "value": rows_checked - expanded_mismatches,
         "details": "Current value matches the expanded name/ticker rules"},
        {"metric": "current_mismatches_ticker_aware_rules", "value": expanded_mismatches,
         "details": "Current value differs from the expanded name/ticker rules"},
        {"metric": "tweets_reclassified_by_ticker_aware_rules", "value": text_reclassified,
         "details": "Tweet text contains a ticker/spelling variant missed by the original helper"},
    ]
    for code, label in ((0, "neither"), (1, "bitcoin_only"), (2, "dogecoin_only"), (3, "both")):
        report.append({
            "metric": f"updated_{label}",
            "value": updated_values[code],
            "details": f"Updated coin_indicator={code}",
        })

    with OUTPUT.open("w", newline="", encoding="utf-8") as target:
        writer = csv.DictWriter(target, fieldnames=["metric", "value", "details"])
        writer.writeheader()
        writer.writerows(report)

    print(f"Rows checked: {rows_checked:,}")
    print(f"Current matches to original helper: {rows_checked - legacy_mismatches:,}; to expanded rules: {rows_checked - expanded_mismatches:,}")
    print(f"Tweet texts reclassified by expanded rules: {text_reclassified:,}")
    print(f"Audit report: {OUTPUT}")


if __name__ == "__main__":
    main()
