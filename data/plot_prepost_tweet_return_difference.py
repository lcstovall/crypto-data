#!/usr/bin/env python3
"""Plot individual DOGE burst pre/post return differences.

The event sample is the intersection of coin-specific tweet bursts in the
quiet-time matched event file and isolated crypto tweets with minute-candle
measurements in ``crypto_event_prepost_pairs.csv``. The outcome for each tweet
is the five-minute post-tweet return minus the fifteen-minute pre-tweet return.
Only DOGE bursts with minute-candle measurements are included. The figure is a
descriptive pre/post comparison, not adjusted against quiet-time controls, and
does not establish causation. A manual review identified all candidate bursts
from November 2024 onward as Department of Government Efficiency references;
those rows are saved separately and excluded from the crypto figure.
"""

from pathlib import Path
from datetime import timezone

import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
import pandas as pd
from scipy.stats import t


DATA = Path(__file__).resolve().parent
EVENTS = DATA / "figures" / "quiet_time_matched_event_rows.csv"
PAIRS = DATA / "processed" / "crypto_event_prepost_pairs.csv"
OUT = DATA / "figures"
EVENT_ROWS = OUT / "tweet_prepost_return_difference_doge_event_rows.csv"
GOVERNMENT_EVENTS = OUT / "tweet_prepost_return_difference_government_doge_excluded.csv"
SUMMARY = OUT / "tweet_prepost_return_difference.csv"
FIGURE = OUT / "tweet_prepost_return_difference"


def main():
    events = pd.read_csv(EVENTS, dtype={"tweet_id": str})
    pairs = pd.read_csv(PAIRS, dtype={"crypto_tweet_id": str})
    pairs = pairs.drop_duplicates("crypto_tweet_id").set_index("crypto_tweet_id")
    events = events.loc[events.tweet_id.isin(pairs.index)].copy()

    events = events.loc[events.asset.eq("DOGE")].copy()
    pre = "crypto_doge_pre_return_pct_15m"
    post = "crypto_doge_post_return_pct_5m"
    matched = events.join(pairs[[pre, post]], on="tweet_id", how="inner")
    matched["tweet_time_utc"] = pd.to_datetime(matched.tweet_time_utc, utc=True)
    matched["pre_15m_return_pct"] = pd.to_numeric(matched[pre], errors="coerce")
    matched["post_5m_return_pct"] = pd.to_numeric(matched[post], errors="coerce")
    matched["post_minus_pre_pp"] = matched.post_5m_return_pct - matched.pre_15m_return_pct
    matched = matched.dropna(subset=["post_minus_pre_pp"])
    is_government_doge = matched.tweet_time_utc >= pd.Timestamp("2024-11-01", tz="UTC")
    government = matched.loc[is_government_doge].copy()
    government["exclusion_reason"] = "Manual text review: DOGE refers to the Department of Government Efficiency / government entity"
    matched = matched.loc[~is_government_doge].sort_values("tweet_time_utc").reset_index(drop=True)
    matched.insert(0, "burst_number_chronological", range(1, len(matched) + 1))
    event_output = matched[[
        "burst_number_chronological", "tweet_id", "tweet_time_utc", "tweet_text",
        "pre_15m_return_pct", "post_5m_return_pct", "post_minus_pre_pp",
    ]]
    daily = matched.groupby(matched.tweet_time_utc.dt.strftime("%Y-%m-%d")).agg(
        pre_15m_return_pct=("pre_15m_return_pct", "mean"),
        post_5m_return_pct=("post_5m_return_pct", "mean"),
        post_minus_pre_pp=("post_minus_pre_pp", "mean"),
    )
    n_dates = len(daily)
    mean = float(daily.post_minus_pre_pp.mean())
    se = float(daily.post_minus_pre_pp.std(ddof=1) / np.sqrt(n_dates)) if n_dates > 1 else np.nan
    critical = float(t.ppf(0.975, n_dates - 1)) if n_dates > 1 else np.nan
    summary = pd.DataFrame([{
        "asset": "DOGE",
        "matched_tweet_bursts": len(matched),
        "event_dates": n_dates,
        "mean_pre_15m_return_pct_date_weighted": float(daily.pre_15m_return_pct.mean()),
        "mean_post_5m_return_pct_date_weighted": float(daily.post_5m_return_pct.mean()),
        "mean_post_minus_pre_pp_date_weighted": mean,
        "ci95_low_pp": mean - critical * se if n_dates > 1 else np.nan,
        "ci95_high_pp": mean + critical * se if n_dates > 1 else np.nan,
    }])
    OUT.mkdir(parents=True, exist_ok=True)
    event_output.to_csv(EVENT_ROWS, index=False, float_format="%.8g")
    government[["tweet_id", "tweet_time_utc", "tweet_text", "pre_15m_return_pct", "post_5m_return_pct", "post_minus_pre_pp", "exclusion_reason"]].to_csv(
        GOVERNMENT_EVENTS, index=False, float_format="%.8g"
    )
    summary.to_csv(SUMMARY, index=False, float_format="%.8g")

    plt.rcParams.update({"font.size": 18, "axes.labelsize": 21, "xtick.labelsize": 18, "ytick.labelsize": 18})
    fig, ax = plt.subplots(figsize=(9.0, 5.0))
    x = matched.tweet_time_utc
    y = matched.post_minus_pre_pp
    ax.scatter(x, y, color="#24476b", s=34, alpha=.85, edgecolors="white", linewidths=.35)
    ax.axhline(0, color="#777", lw=1.0, ls="--")
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y", tz=timezone.utc))
    ax.set_xlabel("Tweet Data")
    ax.set_ylabel("Return Difference")
    ax.grid(axis="y", color="#ddd", lw=.7)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    for extension in ("pdf", "png", "svg"):
        fig.savefig(FIGURE.with_suffix(f".{extension}"), bbox_inches="tight", dpi=600 if extension == "png" else None, facecolor="white")
    plt.close(fig)
    print(f"Verified DOGE coin bursts plotted: {len(matched)}")
    print(f"Government-entity DOGE bursts excluded: {len(government)}")
    print(summary.to_string(index=False))
    print(f"Saved {EVENT_ROWS.name}, {GOVERNMENT_EVENTS.name}, {SUMMARY.name}, and figure formats in {OUT}")


if __name__ == "__main__":
    main()
