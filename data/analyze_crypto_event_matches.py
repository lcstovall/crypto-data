#!/usr/bin/env python3
"""Compare isolated crypto-mention tweet events with same-day non-crypto tweets.

This is an exploratory event comparison, not a causal design. It keeps one tweet
after a 60-minute tweet-free gap, matches crypto events to one-to-one non-crypto
controls on the same UTC date, and reports both two-sided and event-day tests.
"""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment
from scipy.stats import wilcoxon


DATA_DIR = Path(__file__).resolve().parent
INPUT = DATA_DIR / "processed" / "tweet_minute_price_changes.csv"
PAIRS_OUTPUT = DATA_DIR / "processed" / "crypto_event_matched_windows.csv"
SUMMARY_OUTPUT = DATA_DIR / "processed" / "crypto_event_match_summary.csv"
HORIZONS = (5, 15, 30, 60)
DECLUSTER_US = 60 * 60 * 1_000_000
METRICS = ("doge_signed", "doge_absolute", "doge_minus_btc")


def independent_events(tweets):
    tweets = tweets.sort_values("tweet_time_utc", kind="stable").reset_index(drop=True).copy()
    timestamp_us = tweets["tweet_time_utc"].dt.as_unit("us").astype("int64").to_numpy()
    keep = np.r_[True, np.diff(timestamp_us) >= DECLUSTER_US]
    events = tweets.loc[keep].copy()
    events["event_day_utc"] = events["tweet_time_utc"].dt.strftime("%Y-%m-%d")
    return events


def match_same_day(events, prior_only):
    """One-to-one minimum-distance match within each day; optionally prior-only."""
    crypto = events.loc[events["crypto_sentiment_label"] != "not_crypto_related"]
    controls = events.loc[events["crypto_sentiment_label"] == "not_crypto_related"]
    pairs = []
    for day, day_crypto in crypto.groupby("event_day_utc", sort=True):
        day_controls = controls.loc[controls["event_day_utc"] == day]
        if day_controls.empty:
            continue
        crypto_seconds = (
            day_crypto["tweet_time_utc"].dt.as_unit("s").astype("int64").to_numpy()
        )
        control_seconds = (
            day_controls["tweet_time_utc"].dt.as_unit("s").astype("int64").to_numpy()
        )
        gap_minutes = np.abs(crypto_seconds[:, None] - control_seconds[None, :]) / 60
        allowed = gap_minutes >= 60
        if prior_only:
            allowed &= control_seconds[None, :] < crypto_seconds[:, None]
        costs = np.where(allowed, gap_minutes, 1e9)
        crypto_indexes, control_indexes = linear_sum_assignment(costs)
        for crypto_index, control_index in zip(crypto_indexes, control_indexes):
            if costs[crypto_index, control_index] >= 1e9:
                continue
            pairs.append(
                (
                    day_crypto.iloc[crypto_index],
                    day_controls.iloc[control_index],
                    float(gap_minutes[crypto_index, control_index]),
                )
            )
    return pairs


def difference(event, control, horizon, metric):
    doge_event = float(event[f"doge_change_{horizon}m_pct"])
    doge_control = float(control[f"doge_change_{horizon}m_pct"])
    btc_event = float(event[f"btc_change_{horizon}m_pct"])
    btc_control = float(control[f"btc_change_{horizon}m_pct"])
    if not all(np.isfinite(value) for value in (doge_event, doge_control, btc_event, btc_control)):
        return np.nan
    if metric == "doge_signed":
        return doge_event - doge_control
    if metric == "doge_absolute":
        return abs(doge_event) - abs(doge_control)
    return (doge_event - btc_event) - (doge_control - btc_control)


def pvalue(values):
    values = np.asarray(values, dtype=float)
    values = values[np.isfinite(values)]
    if len(values) == 0 or not np.any(values != 0):
        return 1.0
    return float(wilcoxon(values).pvalue)


def bh_adjust(rows, p_field, q_field, match_type):
    indexes = [i for i, row in enumerate(rows) if row["match_type"] == match_type]
    indexes.sort(key=lambda i: float(rows[i][p_field]))
    count = len(indexes)
    adjusted = [
        min(float(rows[index][p_field]) * count / rank, 1.0)
        for rank, index in enumerate(indexes, start=1)
    ]
    for position in range(count - 2, -1, -1):
        adjusted[position] = min(adjusted[position], adjusted[position + 1])
    for index, q_value in zip(indexes, adjusted):
        rows[index][q_field] = f"{q_value:.8g}"


def main():
    tweets = pd.read_csv(INPUT, dtype={"tweet_id": str})
    tweets["tweet_time_utc"] = pd.to_datetime(tweets["tweet_time_utc"], utc=True)
    events = independent_events(tweets)
    match_sets = {
        "same_day_nearest": match_same_day(events, prior_only=False),
        "same_day_control_before_tweet": match_same_day(events, prior_only=True),
    }

    pair_rows = []
    summary_rows = []
    for match_type, pairs in match_sets.items():
        for event, control, gap_minutes in pairs:
            record = {
                "match_type": match_type,
                "event_day_utc": event["event_day_utc"],
                "crypto_tweet_id": event["tweet_id"],
                "crypto_tweet_time_utc": event["tweet_time_utc"].strftime("%Y-%m-%d %H:%M:%S"),
                "crypto_sentiment_label": event["crypto_sentiment_label"],
                "crypto_sentiment_compound": event["crypto_sentiment_compound"],
                "crypto_tweet_text": event["tweet_text"],
                "control_tweet_id": control["tweet_id"],
                "control_tweet_time_utc": control["tweet_time_utc"].strftime("%Y-%m-%d %H:%M:%S"),
                "control_tweet_text": control["tweet_text"],
                "control_gap_minutes": f"{gap_minutes:.2f}",
                "control_before_crypto_tweet": int(control["tweet_time_utc"] < event["tweet_time_utc"]),
            }
            for horizon in HORIZONS:
                for asset in ("btc", "doge"):
                    record[f"crypto_{asset}_return_{horizon}m_pct"] = event[f"{asset}_change_{horizon}m_pct"]
                    record[f"control_{asset}_return_{horizon}m_pct"] = control[f"{asset}_change_{horizon}m_pct"]
                record[f"doge_minus_btc_crypto_{horizon}m_pp"] = (
                    float(event[f"doge_change_{horizon}m_pct"])
                    - float(event[f"btc_change_{horizon}m_pct"])
                )
                record[f"doge_minus_btc_control_{horizon}m_pp"] = (
                    float(control[f"doge_change_{horizon}m_pct"])
                    - float(control[f"btc_change_{horizon}m_pct"])
                )
            pair_rows.append(record)

        for horizon in HORIZONS:
            for metric in METRICS:
                diffs = []
                for event, control, _ in pairs:
                    value = difference(event, control, horizon, metric)
                    if np.isfinite(value):
                        diffs.append((event["event_day_utc"], value))
                day_frame = pd.DataFrame(diffs, columns=["event_day_utc", "difference_pct"])
                event_days = day_frame.groupby("event_day_utc")["difference_pct"].mean()
                summary_rows.append(
                    {
                        "match_type": match_type,
                        "horizon_minutes": horizon,
                        "measure": metric,
                        "matched_pairs": len(day_frame),
                        "event_days": len(event_days),
                        "median_pair_difference_pct": f"{day_frame['difference_pct'].median():.8f}" if len(day_frame) else "",
                        "mean_pair_difference_pct": f"{day_frame['difference_pct'].mean():.8f}" if len(day_frame) else "",
                        "median_event_day_mean_difference_pct": f"{event_days.median():.8f}" if len(event_days) else "",
                        "mean_event_day_mean_difference_pct": f"{event_days.mean():.8f}" if len(event_days) else "",
                        "wilcoxon_pair_p": f"{pvalue(day_frame['difference_pct']):.8g}",
                        "wilcoxon_event_day_p": f"{pvalue(event_days):.8g}",
                    }
                )

    for match_type in match_sets:
        bh_adjust(summary_rows, "wilcoxon_pair_p", "wilcoxon_pair_q_bh", match_type)
        bh_adjust(summary_rows, "wilcoxon_event_day_p", "wilcoxon_event_day_q_bh", match_type)

    PAIRS_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(pair_rows).to_csv(PAIRS_OUTPUT, index=False, encoding="utf-8", float_format="%.12g")
    pd.DataFrame(summary_rows).to_csv(SUMMARY_OUTPUT, index=False, encoding="utf-8")
    for match_type, pairs in match_sets.items():
        days = len({event["event_day_utc"] for event, _, _ in pairs})
        print(f"{match_type}: {len(pairs)} matched crypto events across {days} dates")
    print(f"Matched event details: {PAIRS_OUTPUT}")
    print(f"Matched event summary: {SUMMARY_OUTPUT}")


if __name__ == "__main__":
    main()
