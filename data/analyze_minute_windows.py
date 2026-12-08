#!/usr/bin/env python3
"""Measure tweet-associated BTC/DOGE returns over 5–60 minute windows.

Downloads Binance's public monthly Spot 1-minute Kline archives in memory,
matches each tweet to the last completed minute before it and the equivalent
minute at each horizon, and writes tweet-level changes plus grouped summaries.
"""

import csv
import io
import time
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import pearsonr, spearmanr, ttest_ind


DATA_DIR = Path(__file__).resolve().parent
INPUT = DATA_DIR / "processed" / "tweet_sentiment_analysis.csv"
OUTPUT = DATA_DIR / "processed" / "tweet_minute_price_changes.csv"
SUMMARY = DATA_DIR / "processed" / "minute_window_correlation_summary.csv"
SYMBOLS = {"btc": "BTCUSDT", "doge": "DOGEUSDT"}
HORIZONS = (5, 15, 30, 60)
MINUTE_US = 60_000_000
BASE_URL = "https://data.binance.vision/data/spot/monthly/klines"


def month_range(start, end):
    """Yield YYYY-MM strings from start through end, inclusive."""
    current = pd.Period(start, freq="M")
    final = pd.Period(end, freq="M")
    while current <= final:
        yield str(current)
        current += 1


def download_month(symbol, month):
    url = f"{BASE_URL}/{symbol}/1m/{symbol}-1m-{month}.zip"
    request = urllib.request.Request(url, headers={"User-Agent": "Vol3Doge-minute-analysis/1.0"})
    last_error = None
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                archive_bytes = response.read()
            with zipfile.ZipFile(io.BytesIO(archive_bytes)) as archive:
                csv_names = [name for name in archive.namelist() if name.lower().endswith(".csv")]
                if not csv_names:
                    raise ValueError(f"No CSV found in Binance archive: {url}")
                csv_bytes = archive.read(csv_names[0])
            first_cell = csv_bytes.splitlines()[0].split(b",", 1)[0].strip().lower()
            has_header = not first_cell.lstrip(b"\xef\xbb\xbf").isdigit()
            frame = pd.read_csv(
                io.BytesIO(csv_bytes),
                header=0 if has_header else None,
                usecols=[0, 4],
                dtype=str,
            )
            raw_open = pd.to_numeric(frame.iloc[:, 0], errors="raise").to_numpy(dtype=np.int64)
            close = pd.to_numeric(frame.iloc[:, 1], errors="raise").to_numpy(dtype=np.float64)
            # Binance's published Spot archive changed from milliseconds to
            # microseconds on 2025-01-01. Normalize all rows to epoch micros.
            open_us = raw_open if raw_open.max() > 100_000_000_000_000 else raw_open * 1_000
            return month, open_us, close
        except urllib.error.HTTPError as error:
            if error.code == 404:
                raise RuntimeError(f"Binance archive is missing: {url}") from error
            last_error = error
        except (urllib.error.URLError, TimeoutError, zipfile.BadZipFile, OSError) as error:
            last_error = error
        if attempt < 3:
            time.sleep(2 ** attempt)
    raise RuntimeError(f"Could not download/parse {url}: {last_error}") from last_error


def load_symbol_minutes(symbol, months):
    """Download and combine one symbol's minute candles, sorted by open time."""
    parts = {}
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = [executor.submit(download_month, symbol, month) for month in months]
        for number, future in enumerate(as_completed(futures), start=1):
            month, opens, closes = future.result()
            parts[month] = (opens, closes)
            if number % 12 == 0 or number == len(futures):
                print(f"  {symbol}: downloaded {number}/{len(futures)} monthly archives", flush=True)

    open_parts = [parts[month][0] for month in months if month in parts]
    close_parts = [parts[month][1] for month in months if month in parts]
    opens = np.concatenate(open_parts)
    closes = np.concatenate(close_parts)
    order = np.argsort(opens, kind="stable")
    opens = opens[order]
    closes = closes[order]
    if np.any(np.diff(opens) <= 0):
        raise ValueError(f"Duplicate or out-of-order minute timestamps in {symbol} archive set")
    return opens, closes


def candle_indices(opens, target_open_us):
    """Return the latest candle at/before each requested minute open."""
    indices = np.searchsorted(opens, target_open_us, side="right") - 1
    if np.any(indices < 0) or np.any(indices >= len(opens)):
        raise ValueError("A tweet price window falls outside the downloaded minute archive")
    return indices


def formatted_utc(open_us):
    return pd.to_datetime(open_us, unit="us", utc=True).strftime("%Y-%m-%d %H:%M:%S UTC")


def add_bh_adjusted_pvalues(rows, p_field, q_field):
    """Add Benjamini–Hochberg q-values across the summary's tests."""
    valid = [(index, float(row[p_field])) for index, row in enumerate(rows) if row[p_field] != ""]
    valid.sort(key=lambda item: item[1])
    count = len(valid)
    adjusted = [min(p_value * count / rank, 1.0) for rank, (_, p_value) in enumerate(valid, start=1)]
    for position in range(count - 2, -1, -1):
        adjusted[position] = min(adjusted[position], adjusted[position + 1])
    for (index, _), q_value in zip(valid, adjusted):
        rows[index][q_field] = f"{q_value:.8g}"
    for index, row in enumerate(rows):
        if row[p_field] == "":
            row[q_field] = ""


def score_summary_rows(output):
    rows = []
    coin_indicator = pd.to_numeric(output["coin_indicator"], errors="coerce")
    scopes = (
        ("all_tweets", output, "sentiment_compound"),
        (
            "crypto_related_tweets",
            output.loc[output["crypto_sentiment_label"] != "not_crypto_related"],
            "crypto_sentiment_compound",
        ),
        (
            "bitcoin_mentioned_tweets",
            output.loc[coin_indicator.isin([1, 3])],
            "sentiment_compound",
        ),
        (
            "dogecoin_mentioned_tweets",
            output.loc[coin_indicator.isin([2, 3])],
            "sentiment_compound",
        ),
    )
    for scope, source, score_column in scopes:
        for horizon in HORIZONS:
            for asset in SYMBOLS:
                return_column = f"{asset}_change_{horizon}m_pct"
                start_column = f"{asset}_start_candle_open_utc"
                end_column = f"{asset}_candle_open_{horizon}m_utc"
                usable = source.dropna(subset=[score_column, return_column])
                grouped = (
                    usable.groupby([start_column, end_column], as_index=False)
                    .agg(
                        sentiment=(score_column, "mean"),
                        price_return=(return_column, "first"),
                        tweets=("tweet_id", "count"),
                    )
                    .dropna(subset=["sentiment", "price_return"])
                )
                pearson = pearsonr(grouped["sentiment"], grouped["price_return"])
                spearman = spearmanr(grouped["sentiment"], grouped["price_return"])
                grouped["sentiment_group"] = np.select(
                    [grouped["sentiment"] >= 0.05, grouped["sentiment"] <= -0.05],
                    ["positive", "negative"],
                    default="neutral",
                )
                record = {
                    "scope": scope,
                    "window_minutes": horizon,
                    "asset": asset.upper(),
                    "tweet_count": int(usable.shape[0]),
                    "unique_price_windows": int(grouped.shape[0]),
                    "pearson_r": f"{pearson.statistic:.8f}",
                    "pearson_p": f"{pearson.pvalue:.8g}",
                    "spearman_rho": f"{spearman.statistic:.8f}",
                    "spearman_p": f"{spearman.pvalue:.8g}",
                }
                for label in ("positive", "neutral", "negative"):
                    group = grouped.loc[grouped["sentiment_group"] == label, "price_return"]
                    record[f"{label}_window_count"] = int(group.size)
                    record[f"{label}_mean_return_pct"] = f"{group.mean():.8f}" if group.size else ""
                positive = grouped.loc[grouped["sentiment_group"] == "positive", "price_return"]
                negative = grouped.loc[grouped["sentiment_group"] == "negative", "price_return"]
                if positive.size > 1 and negative.size > 1:
                    comparison = ttest_ind(positive, negative, equal_var=False)
                    record["positive_vs_negative_welch_p"] = f"{comparison.pvalue:.8g}"
                else:
                    record["positive_vs_negative_welch_p"] = ""
                rows.append(record)
    add_bh_adjusted_pvalues(rows, "pearson_p", "pearson_q_bh")
    add_bh_adjusted_pvalues(rows, "positive_vs_negative_welch_p", "positive_vs_negative_welch_q_bh")
    return rows


def main():
    source = pd.read_csv(INPUT, dtype={"tweet_id": str})
    source["tweet_time_utc"] = pd.to_datetime(source["tweet_time_utc"], utc=True)
    source = source.sort_values("tweet_time_utc", kind="stable").reset_index(drop=True)

    # Pin the pandas datetime resolution before converting to epoch microseconds;
    # pandas may otherwise infer microseconds (rather than nanoseconds).
    tweet_us = source["tweet_time_utc"].dt.as_unit("us").astype("int64").to_numpy(dtype=np.int64)
    start_target_us = (tweet_us // MINUTE_US - 1) * MINUTE_US
    horizon_target_us = {
        horizon: ((tweet_us + horizon * MINUTE_US) // MINUTE_US - 1) * MINUTE_US
        for horizon in HORIZONS
    }
    first_month = source["tweet_time_utc"].min().strftime("%Y-%m")
    last_month = source["tweet_time_utc"].max().strftime("%Y-%m")
    months = list(month_range(first_month, last_month))
    print(
        f"Preparing {len(source):,} tweets from {first_month} through {last_month}; "
        f"{len(months)} archive months per asset.",
        flush=True,
    )

    output = source[
        [
            "tweet_id", "tweet_time_utc", "tweet_text", "tweet_url", "coin_indicator",
            "sentiment_label", "crypto_sentiment_label", "sentiment_compound",
            "crypto_sentiment_compound",
        ]
    ].copy()

    for asset, symbol in SYMBOLS.items():
        print(f"Downloading {symbol} 1-minute candles from Binance Public Data...", flush=True)
        opens, closes = load_symbol_minutes(symbol, months)
        start_indices = candle_indices(opens, start_target_us)
        start_opens = opens[start_indices]
        start_prices = closes[start_indices]
        exact_start = start_opens == start_target_us
        output[f"{asset}_start_candle_open_utc"] = formatted_utc(start_opens)
        output[f"{asset}_price_start_usdt"] = np.where(exact_start, start_prices, np.nan)
        start_miss = int(np.count_nonzero(~exact_start))
        if start_miss:
            print(f"  {asset}: {start_miss:,} tweets have no exact baseline minute; their prices/returns will be blank.", flush=True)

        for horizon in HORIZONS:
            target = horizon_target_us[horizon]
            indices = candle_indices(opens, target)
            end_opens = opens[indices]
            end_prices = closes[indices]
            exact_end = end_opens == target
            output[f"{asset}_candle_open_{horizon}m_utc"] = formatted_utc(end_opens)
            valid_window = exact_start & exact_end
            output[f"{asset}_price_{horizon}m_usdt"] = np.where(exact_end, end_prices, np.nan)
            output[f"{asset}_change_{horizon}m_pct"] = np.where(
                valid_window, (end_prices / start_prices - 1) * 100, np.nan
            )
            miss = int(np.count_nonzero(~exact_end))
            if miss:
                print(f"  {asset} +{horizon}m: {miss:,} tweets have no exact horizon minute; affected returns will be blank.", flush=True)
        del opens, closes

    output["tweet_time_utc"] = output["tweet_time_utc"].dt.strftime("%Y-%m-%d %H:%M:%S")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    temp_output = OUTPUT.with_suffix(OUTPUT.suffix + ".tmp")
    output.to_csv(temp_output, index=False, encoding="utf-8", float_format="%.12g")
    temp_output.replace(OUTPUT)

    summary_rows = score_summary_rows(output)
    summary_fields = list(summary_rows[0])
    temp_summary = SUMMARY.with_suffix(SUMMARY.suffix + ".tmp")
    with temp_summary.open("w", newline="", encoding="utf-8") as target:
        writer = csv.DictWriter(target, fieldnames=summary_fields)
        writer.writeheader()
        writer.writerows(summary_rows)
    temp_summary.replace(SUMMARY)

    print(f"Wrote minute-window tweet data: {OUTPUT}")
    print(f"Wrote correlation summary: {SUMMARY}")
    print(f"Analyzed {len(source):,} tweets over {', '.join(map(str, HORIZONS))}-minute horizons.")


if __name__ == "__main__":
    main()
