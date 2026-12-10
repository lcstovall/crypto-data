#!/usr/bin/env python3
"""Rebuild Alden's two DOGE figures using a conservative coin-specific filter.

DOGE matches are evaluated on tweet body text after removing @handles and
URLs. Before 2024-11-12, a direct Dogecoin/Doge coin mention is accepted, as is
Doge paired with crypto-specific context. On/after that date, plain DOGE is
ambiguous with the U.S. government department, so only the explicit coin name
is accepted. This intentionally favors precision over recall.

The trading-activity event rows are a snapshot of Alden's matched event-study
output from origin/main. The hourly figure is rebuilt from the repository's
hourly Binance files and tweet_sentiment_analysis.csv.
"""

from __future__ import annotations

import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import t
from matplotlib.ticker import FuncFormatter


ROOT = Path(__file__).resolve().parent
RAW = ROOT / "raw"
PROCESSED = ROOT / "processed"
FIGURES = ROOT / "figures"
START = pd.Timestamp("2019-07-05 12:00:00")
CUTOFF = pd.Timestamp("2024-07-01 00:00:00")
GOV_DOGE_START = pd.Timestamp("2024-11-12 00:00:00", tz="UTC")
HORIZONS = (5, 15, 30, 60)

BODY_CONTEXT = re.compile(
    r"\b(crypto(?:currency)?|coin|coins|token|blockchain|wallet|holder|holders|"
    r"buy|bought|sell|sold|pay|paid|payment|fee|fees|transaction|block|"
    r"inflationary|price|market|trading|support|investment|invest|mining|mine)\b",
    re.IGNORECASE,
)
POST_2024_CONTEXT = re.compile(
    r"\b(crypto(?:currency)?|coin|coins|token|blockchain|wallet|holder|holders|"
    r"fee|fees|transaction|block|inflationary|price|market|trading|mining|mine)\b",
    re.IGNORECASE,
)
HANDLE_URL = re.compile(r"https?://\S+|www\.\S+|@[A-Za-z0-9_]+", re.IGNORECASE)
DIRECT_COIN = re.compile(r"\bdogecoin\b|\bdoge[ -]+coin\b", re.IGNORECASE)
DOGE_WORD = re.compile(r"\bdoge\b", re.IGNORECASE)
OBVIOUS_DOG_PUN = re.compile(r"origin of doge day afternoon|who let the doge out", re.IGNORECASE)


def doge_is_crypto(text: str, timestamp: pd.Timestamp) -> tuple[bool, str]:
    body = HANDLE_URL.sub(" ", str(text or ""))
    if OBVIOUS_DOG_PUN.search(body):
        return False, "dog/meme wordplay without crypto context"
    if DIRECT_COIN.search(body):
        return True, "explicit Dogecoin/Doge coin in tweet body"
    if timestamp >= GOV_DOGE_START:
        if DOGE_WORD.search(body) and POST_2024_CONTEXT.search(body):
            return True, "Doge with crypto-specific context after ambiguity cutoff"
        return False, "ambiguous DOGE after government-department usage emerged"
    if DOGE_WORD.search(body) and BODY_CONTEXT.search(body):
        return True, "Doge with crypto-specific context"
    return False, "no explicit coin name or crypto-specific context"


def save_figure(fig: plt.Figure, stem: str) -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png", "svg"):
        fig.savefig(FIGURES / f"{stem}.{ext}", dpi=300, bbox_inches="tight")
    plt.close(fig)


def make_activity_figure() -> pd.DataFrame:
    source = pd.read_csv(PROCESSED / "alden_crypto_event_activity_source.csv", dtype={"crypto_tweet_id": str})
    source["event_time"] = pd.to_datetime(source["crypto_tweet_time_utc"], utc=True)
    decisions = [doge_is_crypto(text, ts) for text, ts in zip(source.crypto_tweet_text, source.event_time)]
    source["strict_doge_crypto"] = [x[0] for x in decisions]
    source["filter_reason"] = [x[1] for x in decisions]
    source["event_day_utc"] = pd.to_datetime(source["event_day_utc"], utc=True)
    kept = source.loc[source.strict_doge_crypto].copy()
    kept.to_csv(FIGURES / "alden_doge_activity_event_rows.csv", index=False, encoding="utf-8")

    estimates: list[dict] = []
    for period in ("all_dates", "2021"):
        subset = kept if period == "all_dates" else kept.loc[kept.event_day_utc.dt.year.eq(2021)]
        for measure in ("volume", "trades"):
            for horizon in HORIZONS:
                column = f"did_doge_{measure}_log_ratio_{horizon}m"
                valid = subset.dropna(subset=[column])
                day_values = valid.groupby(valid.event_day_utc.dt.strftime("%Y-%m-%d"))[column].mean().to_numpy(float)
                n = len(day_values)
                mean = float(day_values.mean()) if n else float("nan")
                half = float(t.ppf(0.975, n - 1) * day_values.std(ddof=1) / np.sqrt(n)) if n > 1 else float("nan")
                estimates.append({
                    "period": period, "measure": measure, "horizon_minutes": horizon,
                    "matched_event_dates": n, "mean_difference_log_ratio": mean,
                    "ratio": float(np.exp(mean)), "ratio_ci95_low": float(np.exp(mean - half)),
                    "ratio_ci95_high": float(np.exp(mean + half)),
                })
    result = pd.DataFrame(estimates)
    result.to_csv(FIGURES / "event_study_doge_trading_activity_estimates.csv", index=False, float_format="%.8g")

    fig, ax = plt.subplots(figsize=(7.8, 4.8))
    fig.subplots_adjust(left=0.16, right=0.98, top=0.98, bottom=0.18)
    block = result.loc[result.period.eq("all_dates")]
    max_ci = float(block["ratio_ci95_high"].max())
    upper_y = max(8.0, 10 ** np.ceil(np.log10(max_ci * 1.05)))
    xs = np.arange(len(HORIZONS), dtype=float)
    colors = {"volume": "#111111", "trades": "#ffffff"}
    markers = {"volume": "o", "trades": "s"}
    offsets = {"volume": -0.12, "trades": 0.12}
    for measure, label in (("volume", "Dollar volume"), ("trades", "Trade count")):
        rows = block.loc[block.measure.eq(measure)].sort_values("horizon_minutes")
        y = rows.ratio.to_numpy(float)
        err = np.vstack((y - rows.ratio_ci95_low.to_numpy(float), rows.ratio_ci95_high.to_numpy(float) - y))
        ax.errorbar(xs + offsets[measure], y, yerr=err, fmt=markers[measure], color="#111111",
                    markerfacecolor=colors[measure], markeredgecolor="#111111", capsize=3,
                    linewidth=1.2, markersize=6, label=label)
    ax.axhline(1, color="#666666", linewidth=0.9, linestyle="--")
    ax.set_yscale("log")
    ax.set_ylim(0.5, upper_y)
    ticks = [0.5, 1, 2, 4, 8, 20, 50, 100]
    ticks = [value for value in ticks if value <= upper_y]
    ax.set_yticks(ticks, [f"{value:g}×" for value in ticks])
    ax.set_xticks(xs, [str(h) for h in HORIZONS], fontsize=18)
    ax.tick_params(axis="y", labelsize=18)
    ax.set_xlim(-0.5, len(HORIZONS) - 0.5)
    ax.grid(axis="y", color="#dddddd", linewidth=0.6)
    ax.set_xlabel("Minutes After Tweet", fontsize=19.5, labelpad=8)
    ax.set_ylabel("Normalized Activity Growth", fontsize=19.5)
    ax.legend(loc="upper right", fontsize=16.5, frameon=True)
    save_figure(fig, "event_study_doge_trading_activity")
    return result


def load_hourly(symbol: str) -> pd.DataFrame:
    paths = [RAW / f"Binance_{symbol}.csv", RAW / f"Binance_{symbol}_2023-10-20_to_latest.csv"]
    frames = [pd.read_csv(path) for path in paths]
    raw = pd.concat(frames, ignore_index=True)
    raw["Date"] = pd.to_datetime(raw["Date"], format="ISO8601", utc=True).dt.tz_convert(None)
    raw = raw.drop_duplicates(subset="Date", keep="last").set_index("Date").sort_index()
    return raw[["Volume USDT", "tradecount"]]


def make_hourly_figure() -> dict:
    tweets = pd.read_csv(
        PROCESSED / "tweet_sentiment_analysis.csv",
        usecols=["tweet_id", "tweet_time_utc", "tweet_text", "coin_indicator", "crypto_sentiment_label"],
        dtype={"tweet_id": str},
    ).drop_duplicates(subset="tweet_id")
    tweets["tweet_time_utc"] = pd.to_datetime(tweets["tweet_time_utc"], utc=True)
    tweets = tweets.loc[tweets.tweet_time_utc.between(START.tz_localize("UTC"), CUTOFF.tz_localize("UTC"), inclusive="left")].copy()
    decisions = [doge_is_crypto(text, ts) for text, ts in zip(tweets.tweet_text, tweets.tweet_time_utc)]
    tweets["doge_tweet"] = [x[0] for x in decisions]
    tweets["filter_reason"] = [x[1] for x in decisions]
    tweets["other_crypto_tweet"] = tweets.crypto_sentiment_label.ne("not_crypto_related") & ~tweets.doge_tweet
    tweets["any_tweet"] = True
    tweets["hour"] = tweets.tweet_time_utc.dt.floor("h").dt.tz_localize(None)
    audit = tweets.loc[tweets.coin_indicator.isin([2, 3])].copy()
    audit.to_csv(FIGURES / "alden_doge_tweet_audit.csv", index=False, encoding="utf-8")

    hours = pd.date_range(START, CUTOFF, freq="h", inclusive="left")
    doge, btc = load_hourly("DOGEUSDT"), load_hourly("BTCUSDT")
    hourly = pd.DataFrame(index=hours)
    hourly["doge_trades"] = doge.tradecount.reindex(hours)
    hourly["doge_volume"] = doge["Volume USDT"].reindex(hours)
    hourly["btc_trades"] = btc.tradecount.reindex(hours)
    hourly["btc_volume"] = btc["Volume USDT"].reindex(hours)
    flags = tweets.groupby("hour")[["doge_tweet", "other_crypto_tweet", "any_tweet"]].max()
    hourly = hourly.join(flags.astype(int)).fillna({"doge_tweet": 0, "other_crypto_tweet": 0, "any_tweet": 0})
    hourly = hourly.astype({"doge_tweet": int, "other_crypto_tweet": int, "any_tweet": int})

    event_hours = hourly.index[hourly.doge_tweet.eq(1)]
    event_hours = event_hours[event_hours.year == 2021]
    offsets = np.arange(-6, 7)
    rows = []
    for offset in offsets:
        values = hourly.doge_trades.reindex(event_hours + pd.Timedelta(hours=int(offset))).dropna()
        logs = np.log(values[values > 0])
        n = len(logs)
        mean = float(logs.mean()) if n else np.nan
        se = float(logs.std(ddof=1) / np.sqrt(n)) if n > 1 else np.nan
        rows.append({"offset_hours": int(offset), "n_event_hours": n, "typical_trades": float(np.exp(mean)),
                     "ci95_low_trades": float(np.exp(mean - 1.96 * se)),
                     "ci95_high_trades": float(np.exp(mean + 1.96 * se))})
    result = pd.DataFrame(rows)
    result.to_csv(FIGURES / "hourly_doge_tweet_event_time_2021_estimates.csv", index=False, float_format="%.8g")

    fig, ax = plt.subplots(figsize=(8.1, 4.9))
    r = result
    ax.plot(r.offset_hours, r.typical_trades, color="#888888", linewidth=1, zorder=2)
    ax.errorbar(r.offset_hours, r.typical_trades,
                yerr=[r.typical_trades - r.ci95_low_trades, r.ci95_high_trades - r.typical_trades],
                fmt="o", color="#111111", markerfacecolor="#111111", capsize=3,
                linewidth=1.1, markersize=5, zorder=3)
    ax.axvline(0, color="#bbbbbb", linewidth=0.8)
    ax.set_xticks(offsets)
    ax.tick_params(axis="both", labelsize=18)
    ax.set_xlabel("Hours Relative to Tweet", fontsize=19.5, labelpad=8)
    ax.set_ylabel("Number of Trades", fontsize=19.5, labelpad=8)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:,.0f}"))
    ax.grid(axis="y", color="#dddddd", linewidth=0.6)
    fig.subplots_adjust(left=0.15, right=0.98, top=0.97, bottom=0.17)
    save_figure(fig, "hourly_doge_tweet_event_time_2021")
    return {
        "keyword_labeled_tweets": int(audit.shape[0]),
        "strict_coin_tweets": int(tweets.doge_tweet.sum()),
        "strict_coin_hours": int(hourly.doge_tweet.sum()),
        "strict_coin_tweets_2021": int(tweets.loc[tweets.doge_tweet & tweets.tweet_time_utc.dt.year.eq(2021)].shape[0]),
        "strict_coin_hours_2021": int(len(event_hours)),
        "hour_zero_typical_trades": float(result.loc[result.offset_hours.eq(0), "typical_trades"].iloc[0]),
    }


def main() -> None:
    activity = make_activity_figure()
    hourly = make_hourly_figure()
    print("DOGE-specific matched activity estimates:")
    print(activity.to_string(index=False))
    print("\nHourly figure counts and event-hour estimate:")
    print(hourly)
    print(f"\nFigures and audit files saved in {FIGURES}")


if __name__ == "__main__":
    main()
