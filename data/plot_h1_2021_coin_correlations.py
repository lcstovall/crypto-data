#!/usr/bin/env python3
"""Plot date-conditioned H1 2021 mention/return correlations for DOGE and BTC."""

from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data" / "processed" / "tweet_minute_price_changes.csv"
OUT_DIR = ROOT / "data" / "figures"
HORIZONS = (5, 15, 30, 60)
ASSETS = ("DOGE", "BTC")
PERMUTATIONS = 20_000
SEED = 43_121


def make_windows(source, asset, horizon):
    """Collapse repeated price windows and flag a matching coin mention."""
    prefix = asset.lower()
    return_column = f"{prefix}_change_{horizon}m_pct"
    start_column = f"{prefix}_start_candle_open_utc"
    end_column = f"{prefix}_candle_open_{horizon}m_utc"
    mentioned_codes = [2, 3] if asset == "DOGE" else [1, 3]
    usable = source.dropna(subset=[return_column, start_column, end_column]).copy()
    usable["coin_mention"] = usable["coin_indicator"].isin(mentioned_codes)
    return (
        usable.groupby([start_column, end_column], sort=True, as_index=False)
        .agg(
            tweet_day=("tweet_time_utc", "first"),
            coin_mention=("coin_mention", "max"),
            coin_return_pct=(return_column, "first"),
        )
        .assign(tweet_day=lambda frame: frame["tweet_day"].dt.strftime("%Y-%m-%d"))
    )


def date_blocks(windows):
    """Keep dates with both coin-mention and comparison tweet windows."""
    blocks = []
    for _, day in windows.groupby("tweet_day", sort=True):
        labels = day["coin_mention"].to_numpy(dtype=bool)
        returns = day["coin_return_pct"].to_numpy(dtype=float)
        if labels.any() and (~labels).any():
            blocks.append((returns, labels))
    return blocks


def within_date_correlation(blocks):
    numerator = 0.0
    x_sum_squares = 0.0
    y_sum_squares = 0.0
    for returns, labels in blocks:
        n = len(labels)
        k = int(labels.sum())
        centered_returns = returns - returns.mean()
        numerator += centered_returns[labels].sum()
        x_sum_squares += k * (n - k) / n
        y_sum_squares += np.square(centered_returns).sum()
    return numerator / np.sqrt(x_sum_squares * y_sum_squares)


def permutation_pvalue(blocks, observed, rng):
    """Two-sided label permutation, preserving mention counts within each date."""
    centered = []
    denominator = 0.0
    for returns, labels in blocks:
        n = len(labels)
        k = int(labels.sum())
        centered_returns = returns - returns.mean()
        centered.append((centered_returns, k))
        denominator += k * (n - k) / n
    y_sum_squares = sum(np.square(values).sum() for values, _ in centered)
    denominator = np.sqrt(denominator * y_sum_squares)
    null_statistics = np.zeros(PERMUTATIONS, dtype=float)
    for values, k in centered:
        random_keys = rng.random((PERMUTATIONS, len(values)))
        selected = np.argpartition(random_keys, k - 1, axis=1)[:, :k]
        null_statistics += values[selected].sum(axis=1)
    null_statistics /= denominator
    exceedances = int(np.count_nonzero(np.abs(null_statistics) >= abs(observed) - 1e-14))
    return (exceedances + 1) / (PERMUTATIONS + 1)


def bh_adjust(p_values):
    """Benjamini-Hochberg adjustment over all eight coin/horizon tests."""
    order = np.argsort(p_values)
    adjusted = np.empty(len(p_values), dtype=float)
    running = 1.0
    for rank_index in range(len(order) - 1, -1, -1):
        index = order[rank_index]
        rank = rank_index + 1
        running = min(running, p_values[index] * len(p_values) / rank)
        adjusted[index] = running
    return adjusted


def draw_figure(asset, asset_results):
    prefix = "Dogecoin" if asset == "DOGE" else "Bitcoin"
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
            "font.size": 9,
            "axes.labelsize": 10,
            "axes.titlesize": 12,
            "xtick.labelsize": 9,
            "ytick.labelsize": 9,
            "svg.fonttype": "none",
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )
    fig, ax = plt.subplots(figsize=(7.2, 5.0))
    fig.subplots_adjust(left=0.13, right=0.97, top=0.84, bottom=0.16)
    x = np.array([row["horizon_minutes"] for row in asset_results], dtype=float)
    y = np.array([row["within_date_point_biserial_r"] for row in asset_results])
    ax.plot(x, y, color="#303030", linewidth=1.4, zorder=2)
    ax.scatter(x, y, s=42, color="#111111", edgecolor="white", linewidth=0.7, zorder=3)
    ax.axhline(0, color="#777777", linewidth=0.9, linestyle=(0, (4, 3)), zorder=1)
    ax.set_xlim(0, 66)
    ax.set_ylim(-0.12, 0.66)
    ax.set_xticks(HORIZONS, [f"{h}" for h in HORIZONS])
    ax.set_yticks(np.arange(-0.1, 0.61, 0.1))
    ax.set_xlabel("Post-tweet return horizon (minutes)", labelpad=7)
    ax.set_ylabel("Within-date point-biserial correlation (r)", labelpad=7)
    ax.grid(axis="y", color="#d9d9d9", linewidth=0.55)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.spines["left"].set_color("#666666")
    ax.spines["bottom"].set_color("#666666")

    if asset == "DOGE":
        offsets = [(8, 2), (8, 1), (12, 16), (-10, 18)]
    else:
        offsets = [(8, 16), (8, 16), (12, 16), (-10, 48)]
    for row, offset in zip(asset_results, offsets):
        ax.annotate(
            f"r = {row['within_date_point_biserial_r']:.3f}\nBH q = {row['bh_q_all_8_tests']:.4f}",
            (row["horizon_minutes"], row["within_date_point_biserial_r"]),
            xytext=offset,
            textcoords="offset points",
            ha="left" if offset[0] > 0 else "right",
            va="bottom" if offset[1] >= 0 else "top",
            fontsize=8,
            color="#222222",
        )

    fig.suptitle(
        f"{prefix}-mention tweets and {asset} returns (H1 2021)",
        x=0.13,
        y=0.96,
        ha="left",
        fontsize=12,
        fontweight="normal",
    )
    base = OUT_DIR / f"h1_2021_{asset.lower()}_tweet_correlation"
    svg_path = base.with_suffix(".svg")
    fig.savefig(svg_path, bbox_inches="tight")
    svg_text = svg_path.read_text(encoding="utf-8")
    svg_path.write_text(
        "\n".join(line.rstrip() for line in svg_text.splitlines()) + "\n",
        encoding="utf-8",
    )
    fig.savefig(base.with_suffix(".pdf"), bbox_inches="tight")
    fig.savefig(base.with_suffix(".png"), dpi=600, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def main():
    source = pd.read_csv(INPUT, dtype={"tweet_id": str})
    source["tweet_time_utc"] = pd.to_datetime(source["tweet_time_utc"], utc=True)
    source = source.loc[
        (source["tweet_time_utc"] >= "2021-01-01")
        & (source["tweet_time_utc"] < "2021-07-01")
    ].sort_values("tweet_time_utc", kind="stable")

    rng = np.random.default_rng(SEED)
    results = []
    for asset in ASSETS:
        for horizon in HORIZONS:
            windows = make_windows(source, asset, horizon)
            blocks = date_blocks(windows)
            coefficient = within_date_correlation(blocks)
            p_value = permutation_pvalue(blocks, coefficient, rng)
            results.append(
                {
                    "asset": asset,
                    "horizon_minutes": horizon,
                    "active_dates": len(blocks),
                    "windows_on_active_dates": sum(len(values) for values, _ in blocks),
                    "mention_windows": sum(int(labels.sum()) for _, labels in blocks),
                    "other_tweet_windows": sum(
                        len(labels) - int(labels.sum()) for _, labels in blocks
                    ),
                    "within_date_point_biserial_r": coefficient,
                    "permutation_p_two_sided": p_value,
                }
            )

    q_values = bh_adjust(np.array([row["permutation_p_two_sided"] for row in results]))
    for row, q_value in zip(results, q_values):
        row["bh_q_all_8_tests"] = q_value

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    summary = pd.DataFrame(results)
    summary.to_csv(OUT_DIR / "h1_2021_coin_tweet_correlations.csv", index=False, float_format="%.8g")
    for asset in ASSETS:
        draw_figure(asset, [row for row in results if row["asset"] == asset])
    print(summary.to_string(index=False))
    print(f"Saved DOGE and BTC figures and summary under {OUT_DIR}")


if __name__ == "__main__":
    main()
