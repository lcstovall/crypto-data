#!/usr/bin/env python3
"""Plot the matched pre/post trading-activity estimates for DOGE.

Reads the trading-activity columns written by analyze_crypto_event_study.py and
plots, for each window length, how much more DOGE volume and trade count grew
after crypto tweets than after same-day earlier control tweets.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import t

import paper_style


DATA_DIR = Path(__file__).resolve().parent
PAIRS = DATA_DIR / "processed" / "crypto_event_prepost_pairs.csv"
SUMMARY = DATA_DIR / "processed" / "crypto_event_prepost_activity_summary.csv"
ESTIMATES_OUTPUT = paper_style.OUT_DIR / "event_study_doge_trading_activity_estimates.csv"
HORIZONS = (5, 15, 30, 60)
MATCH_TYPE = "same_day_control_before_tweet"
PERIODS = {"all_dates": "All dates", "2021": "2021"}
MEASURES = {"volume": "Dollar volume", "trades": "Trade count"}
TICK_SIZE, LABEL_SIZE = 15, 16  # larger numbers and labels for the paper


def load_estimates():
    pairs = pd.read_csv(PAIRS, parse_dates=["event_day_utc"])
    pairs = pairs.loc[pairs["match_type"].eq(MATCH_TYPE)]
    summary = pd.read_csv(SUMMARY)
    summary = summary.loc[summary["match_type"].eq(MATCH_TYPE)]

    rows = []
    for period in PERIODS:
        subset = pairs if period == "all_dates" else pairs.loc[pairs["event_day_utc"].dt.year == int(period)]
        for measure in MEASURES:
            for horizon in HORIZONS:
                column = f"did_doge_{measure}_log_ratio_{horizon}m"
                valid = subset.dropna(subset=[column])
                # Average within date so each event date gets equal weight (as in the summary).
                values = valid.groupby(valid["event_day_utc"].dt.strftime("%Y-%m-%d"))[column].mean().to_numpy()
                n_dates = len(values)
                mean = float(values.mean())
                half = float(t.ppf(0.975, n_dates - 1) * values.std(ddof=1) / np.sqrt(n_dates))
                q = summary.loc[
                    summary["period"].eq(period)
                    & summary["measure"].eq(f"doge_{measure}_log_ratio")
                    & summary["horizon_minutes"].eq(horizon),
                    "wilcoxon_event_day_q_bh",
                ].iloc[0]
                rows.append({
                    "period": period,
                    "measure": measure,
                    "horizon_minutes": horizon,
                    "event_dates": n_dates,
                    "mean_did_log_ratio": mean,
                    "ci95_t_low_log": mean - half,
                    "ci95_t_high_log": mean + half,
                    "ratio": np.exp(mean),
                    "ratio_ci95_low": np.exp(mean - half),
                    "ratio_ci95_high": np.exp(mean + half),
                    "wilcoxon_bh_q": q,
                })
    return pd.DataFrame(rows)


def draw_figure(estimates):
    with paper_style.paper_rc():
        fig, axes = plt.subplots(1, 2, figsize=paper_style.FIGSIZE, sharey=True)
        fig.subplots_adjust(left=0.12, right=0.98, top=0.97, bottom=0.2, wspace=0.08)
        x = np.arange(len(HORIZONS), dtype=float)
        offsets = {"volume": -0.16, "trades": 0.16}
        markers = {"volume": "o", "trades": "s"}
        fills = {"volume": "#151515", "trades": "white"}

        for ax, (period, period_label) in zip(axes, PERIODS.items()):
            block = estimates.loc[estimates["period"].eq(period)]
            for measure, label in MEASURES.items():
                rows = block.loc[block["measure"].eq(measure)].sort_values("horizon_minutes")
                y = rows["ratio"].to_numpy()
                yerr = np.vstack((y - rows["ratio_ci95_low"], rows["ratio_ci95_high"] - y))
                style = dict(paper_style.POINT, fmt=markers[measure])
                ax.errorbar(x + offsets[measure], y, yerr=yerr, markerfacecolor=fills[measure],
                            markeredgecolor="#151515", label=label, **style)
                # q-values are reported in the caption/text and in the estimates CSV, not on the figure.
            ax.axhline(1, **paper_style.ZERO_LINE)
            ax.set_yscale("log")
            ax.set_ylim(0.8, 5.5)
            ax.set_yticks([1, 2, 4])
            ax.set_yticklabels(["1×", "2×", "4×"])
            ax.minorticks_off()
            ax.set_xticks(x, [str(h) for h in HORIZONS])
            ax.set_xlim(-0.5, len(HORIZONS) - 0.5)
            # No panel titles: the caption identifies the panels (left: all dates, right: 2021)
            ax.tick_params(axis="both", labelsize=TICK_SIZE)
            paper_style.style_axes(ax)

        axes[0].set_ylabel("Normalized activity growth after tweet", fontsize=LABEL_SIZE, labelpad=7)
        fig.supxlabel("Window length (minutes)", y=0.08, fontsize=LABEL_SIZE)
        # Boxed legend in the empty upper area of the left panel. No figure or panel titles:
        # the paper's LaTeX caption describes the figure.
        legend = axes[0].legend(loc="upper right", frameon=True, fancybox=False, fontsize=TICK_SIZE,
                                borderpad=0.6, handletextpad=0.5)
        legend.get_frame().set_edgecolor("#666666")
        legend.get_frame().set_linewidth(0.8)
        paper_style.save_figure(fig, "event_study_doge_trading_activity")
        plt.close(fig)


def main():
    estimates = load_estimates()
    paper_style.OUT_DIR.mkdir(parents=True, exist_ok=True)
    estimates.to_csv(ESTIMATES_OUTPUT, index=False, float_format="%.8g")
    draw_figure(estimates)
    print(estimates[["period", "measure", "horizon_minutes", "event_dates", "ratio", "ratio_ci95_low", "ratio_ci95_high", "wilcoxon_bh_q"]].round(3).to_string(index=False))
    print(f"Saved under {paper_style.OUT_DIR}")


if __name__ == "__main__":
    main()
