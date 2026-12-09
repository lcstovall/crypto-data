#!/usr/bin/env python3
"""Plot matched pre/post DOGE tweet estimates for H1 2021."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import t

from coin_detection import DOGECOIN_PATTERN


DATA_DIR = Path(__file__).resolve().parent
INPUT = DATA_DIR / "processed" / "crypto_event_prepost_pairs.csv"
OUT_DIR = DATA_DIR / "figures"
SUMMARY_OUTPUT = OUT_DIR / "h1_2021_doge_event_study_estimates.csv"
HORIZONS = (5, 15, 30, 60)
MATCH_TYPE = "same_day_control_before_tweet"


def exact_sign_flip_p(values):
    """Exact two-sided sign-flip test across independent event dates."""
    values = np.asarray(values, dtype=float)
    values = values[np.isfinite(values)]
    if not len(values):
        return np.nan
    observed = abs(values.mean())
    signs = np.array(np.meshgrid(*[[-1.0, 1.0]] * len(values))).T.reshape(-1, len(values))
    null_means = signs @ values / len(values)
    return float(np.mean(np.abs(null_means) >= observed - 1e-12))


def bh_adjust(p_values):
    order = np.argsort(p_values)
    adjusted = np.empty(len(p_values), dtype=float)
    running = 1.0
    for rank_index in range(len(order) - 1, -1, -1):
        index = order[rank_index]
        rank = rank_index + 1
        running = min(running, p_values[index] * len(p_values) / rank)
        adjusted[index] = running
    return adjusted


def load_estimates():
    pairs = pd.read_csv(
        INPUT,
        dtype={"crypto_tweet_id": str, "control_tweet_id": str},
        parse_dates=["event_day_utc", "crypto_tweet_time_utc", "control_tweet_time_utc"],
    )
    pairs = pairs.loc[
        pairs["match_type"].eq(MATCH_TYPE)
        & pairs["event_day_utc"].ge("2021-01-01")
        & pairs["event_day_utc"].lt("2021-07-01")
        & pairs["crypto_tweet_text"].fillna("").map(
            lambda text: bool(DOGECOIN_PATTERN.search(text))
        )
    ].copy()

    rows = []
    for horizon in HORIZONS:
        outcome = f"did_doge_directional_{horizon}m_pp"
        valid = pairs.dropna(subset=[outcome])
        # Average within date so each tweet event date gets equal weight.
        by_date = valid.groupby(valid["event_day_utc"].dt.strftime("%Y-%m-%d"))[outcome].mean()
        values = by_date.to_numpy(dtype=float)
        n_dates = len(values)
        mean = float(values.mean()) if n_dates else np.nan
        if n_dates > 1:
            standard_error = float(values.std(ddof=1) / np.sqrt(n_dates))
            critical = float(t.ppf(0.975, n_dates - 1))
            ci_low = mean - critical * standard_error
            ci_high = mean + critical * standard_error
        else:
            ci_low = ci_high = np.nan
        rows.append(
            {
                "period": "H1 2021",
                "horizon_minutes": horizon,
                "matched_doge_tweet_events": int(len(valid)),
                "event_dates": n_dates,
                "mean_did_doge_return_pp": mean,
                "ci95_t_low_pp": ci_low,
                "ci95_t_high_pp": ci_high,
                "exact_sign_flip_p": exact_sign_flip_p(values),
            }
        )

    q_values = bh_adjust(np.array([row["exact_sign_flip_p"] for row in rows]))
    for row, q_value in zip(rows, q_values):
        row["bh_q_four_horizons"] = q_value
    return pd.DataFrame(rows)


def draw_figure(estimates):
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
    fig.subplots_adjust(left=0.14, right=0.97, top=0.83, bottom=0.16)
    x = np.arange(len(estimates), dtype=float)
    y = estimates["mean_did_doge_return_pp"].to_numpy()
    low = estimates["ci95_t_low_pp"].to_numpy()
    high = estimates["ci95_t_high_pp"].to_numpy()
    yerr = np.vstack((y - low, high - y))
    ax.errorbar(
        x,
        y,
        yerr=yerr,
        fmt="o",
        color="#151515",
        ecolor="#444444",
        elinewidth=1.2,
        capsize=3.5,
        markersize=5.5,
        zorder=3,
    )
    ax.axhline(0, color="#777777", linewidth=0.9, linestyle=(0, (4, 3)), zorder=1)
    ax.set_xlim(-0.45, len(estimates) - 0.55)
    y_min = min(float(np.nanmin(low)), 0.0)
    y_max = max(float(np.nanmax(high)), 0.0)
    span = max(y_max - y_min, 1.0)
    ax.set_ylim(y_min - span * 0.12, y_max + span * 0.18)
    ax.set_xticks(x, [str(int(value)) for value in estimates["horizon_minutes"]])
    ax.set_xlabel("Return window after tweet (minutes)", labelpad=7)
    ax.set_ylabel("Matched difference-in-differences (percentage points)", labelpad=7)
    ax.grid(axis="y", color="#d9d9d9", linewidth=0.55)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.spines["left"].set_color("#666666")
    ax.spines["bottom"].set_color("#666666")

    for index, row in estimates.iterrows():
        label = (
            f"{row['mean_did_doge_return_pp']:.2f} pp"
            f"\n95% CI [{row['ci95_t_low_pp']:.2f}, {row['ci95_t_high_pp']:.2f}]"
            f"\nBH q = {row['bh_q_four_horizons']:.3f}"
        )
        ax.annotate(
            label,
            (x[index], y[index]),
            xytext=(0, 8 if y[index] <= 0 else -8),
            textcoords="offset points",
            ha="center",
            va="bottom" if y[index] <= 0 else "top",
            fontsize=7.4,
            color="#222222",
        )

    fig.suptitle(
        "Matched DOGE tweet event study (H1 2021)",
        x=0.14,
        y=0.96,
        ha="left",
        fontsize=12,
        fontweight="normal",
    )
    fig.text(
        0.14,
        0.885,
        "6 DOGE tweet events across 6 dates; each control tweet came earlier that day",
        ha="left",
        va="top",
        fontsize=8.5,
        color="#444444",
    )

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    base = OUT_DIR / "h1_2021_doge_matched_event_study"
    svg_path = base.with_suffix(".svg")
    fig.savefig(svg_path, bbox_inches="tight")
    svg_text = svg_path.read_text(encoding="utf-8")
    svg_path.write_text("\n".join(line.rstrip() for line in svg_text.splitlines()) + "\n", encoding="utf-8")
    fig.savefig(base.with_suffix(".pdf"), bbox_inches="tight")
    fig.savefig(base.with_suffix(".png"), dpi=600, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def main():
    estimates = load_estimates()
    estimates.to_csv(SUMMARY_OUTPUT, index=False, float_format="%.8g")
    draw_figure(estimates)
    print(estimates.to_string(index=False))
    print(f"Saved H1 2021 matched event-study outputs under {OUT_DIR}")


if __name__ == "__main__":
    main()
