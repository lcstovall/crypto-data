#!/usr/bin/env python3
"""Pre/post matched event study for isolated crypto-related Musk tweets.

Uses Binance daily 1-minute Spot Kline archives to compare equally sized price
windows immediately before and after each event. Same-day non-crypto tweet
controls are matched one-to-one; the primary control set occurs before the
crypto tweet. Outcomes are descriptive and do not establish causation.
"""

import io
import time
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon


DATA_DIR = Path(__file__).resolve().parent
INPUT = DATA_DIR / "processed" / "crypto_event_matched_windows.csv"
PAIRS_OUTPUT = DATA_DIR / "processed" / "crypto_event_prepost_pairs.csv"
SUMMARY_OUTPUT = DATA_DIR / "processed" / "crypto_event_prepost_summary.csv"
ACTIVITY_SUMMARY_OUTPUT = DATA_DIR / "processed" / "crypto_event_prepost_activity_summary.csv"
HORIZONS = (5, 15, 30, 60)
MATCH_TYPES = ("same_day_control_before_tweet", "same_day_nearest")
ASSETS = {"btc": "BTCUSDT", "doge": "DOGEUSDT"}
MINUTE_US = 60_000_000
BASE_URL = "https://data.binance.vision/data/spot/daily/klines"
METRICS = ("doge_directional", "doge_volatility", "doge_minus_btc")
# Trading-activity outcomes: log(post-window total / pre-window total), then
# event minus control. Binance kline columns 7 and 8 are quote-asset (USDT)
# volume and number of trades.
ACTIVITY_FIELDS = {"volume_usdt": "volume", "trades": "trades"}


def download_day(symbol, day):
    url = f"{BASE_URL}/{symbol}/1m/{symbol}-1m-{day}.zip"
    request = urllib.request.Request(url, headers={"User-Agent": "Vol3Doge-event-study/1.0"})
    last_error = None
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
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
                usecols=[0, 4, 7, 8],
                dtype=str,
            )
            raw_open = pd.to_numeric(frame.iloc[:, 0], errors="raise").to_numpy(dtype=np.int64)
            close = pd.to_numeric(frame.iloc[:, 1], errors="raise").to_numpy(dtype=np.float64)
            quote_volume = pd.to_numeric(frame.iloc[:, 2], errors="raise").to_numpy(dtype=np.float64)
            trades = pd.to_numeric(frame.iloc[:, 3], errors="raise").to_numpy(dtype=np.float64)
            open_us = raw_open if raw_open.max() > 100_000_000_000_000 else raw_open * 1_000
            order = np.argsort(open_us, kind="stable")
            return symbol, day, open_us[order], close[order], quote_volume[order], trades[order]
        except urllib.error.HTTPError as error:
            if error.code == 404:
                raise RuntimeError(f"Missing Binance daily archive: {url}") from error
            last_error = error
        except (urllib.error.URLError, TimeoutError, zipfile.BadZipFile, OSError) as error:
            last_error = error
        if attempt < 3:
            time.sleep(2**attempt)
    raise RuntimeError(f"Could not download/parse {url}: {last_error}") from last_error


def candle_price(day_data, symbol, timestamp_us):
    """Find the exact requested minute; return actual open and close or NaNs."""
    day = pd.to_datetime(timestamp_us, unit="us", utc=True).strftime("%Y-%m-%d")
    if (symbol, day) not in day_data:
        return np.nan, np.nan, False
    opens, closes = day_data[(symbol, day)][:2]
    index = np.searchsorted(opens, timestamp_us, side="left")
    if index >= len(opens) or opens[index] != timestamp_us:
        return np.nan, np.nan, False
    return int(opens[index]), float(closes[index]), True


def window_activity(day_data, symbol, first_open_us, minutes):
    """Sum USDT volume and trade count over `minutes` consecutive candles.

    Returns NaNs unless every minute candle in the window exists exactly.
    """
    totals = {"volume_usdt": 0.0, "trades": 0.0}
    for step in range(minutes):
        timestamp_us = first_open_us + step * MINUTE_US
        day = pd.to_datetime(timestamp_us, unit="us", utc=True).strftime("%Y-%m-%d")
        if (symbol, day) not in day_data:
            return {key: np.nan for key in totals}
        opens, _, volumes, trades = day_data[(symbol, day)]
        index = np.searchsorted(opens, timestamp_us, side="left")
        if index >= len(opens) or opens[index] != timestamp_us:
            return {key: np.nan for key in totals}
        totals["volume_usdt"] += float(volumes[index])
        totals["trades"] += float(trades[index])
    return totals


def event_activity(day_data, symbol, timestamp, horizon):
    """Activity in the same candles the pre and post returns span.

    The pre window is the `horizon` fully closed minutes ending at the baseline
    candle; the post window is the next `horizon` minutes, starting with the
    minute that contains the tweet.
    """
    base_open = minute_open_before(timestamp)
    pre = window_activity(day_data, symbol, base_open - (horizon - 1) * MINUTE_US, horizon)
    post = window_activity(day_data, symbol, base_open + MINUTE_US, horizon)
    return pre, post


def log_ratio(post, pre):
    if not (np.isfinite(post) and np.isfinite(pre)) or post <= 0 or pre <= 0:
        return np.nan
    return float(np.log(post / pre))


def minute_open_before(timestamp, horizon=0):
    """Last fully closed candle aligned to the same minute offset."""
    timestamp_us = int(timestamp.value // 1_000)
    return ((timestamp_us + horizon * MINUTE_US) // MINUTE_US - 1) * MINUTE_US


def event_measures(day_data, symbol, timestamp, horizon):
    base_target = minute_open_before(timestamp)
    pre_target = minute_open_before(timestamp, -horizon)
    post_target = minute_open_before(timestamp, horizon)
    base_open, base_price, base_ok = candle_price(day_data, symbol, base_target)
    pre_open, pre_price, pre_ok = candle_price(day_data, symbol, pre_target)
    post_open, post_price, post_ok = candle_price(day_data, symbol, post_target)
    if not (base_ok and pre_ok and post_ok):
        return {
            "base_open_utc": pd.to_datetime(base_open, unit="us", utc=True) if base_ok else pd.NaT,
            "pre_open_utc": pd.to_datetime(pre_open, unit="us", utc=True) if pre_ok else pd.NaT,
            "post_open_utc": pd.to_datetime(post_open, unit="us", utc=True) if post_ok else pd.NaT,
            "pre_return_pct": np.nan,
            "post_return_pct": np.nan,
            "exact_candles": 0,
        }
    return {
        "base_open_utc": pd.to_datetime(base_open, unit="us", utc=True),
        "pre_open_utc": pd.to_datetime(pre_open, unit="us", utc=True),
        "post_open_utc": pd.to_datetime(post_open, unit="us", utc=True),
        "pre_return_pct": (base_price / pre_price - 1) * 100,
        "post_return_pct": (post_price / base_price - 1) * 100,
        "exact_candles": 1,
    }


def wilcoxon_p(values):
    values = np.asarray(values, dtype=float)
    values = values[np.isfinite(values)]
    if not len(values) or not np.any(values != 0):
        return 1.0
    return float(wilcoxon(values).pvalue)


def add_bh_qvalues(rows, p_field, q_field, match_type, period):
    indexes = [
        i for i, row in enumerate(rows)
        if row["match_type"] == match_type and row["period"] == period
    ]
    indexes.sort(key=lambda i: float(rows[i]["wilcoxon_event_day_p"]))
    total = len(indexes)
    q_values = [
        min(float(rows[index][p_field]) * total / rank, 1.0)
        for rank, index in enumerate(indexes, start=1)
    ]
    for position in range(total - 2, -1, -1):
        q_values[position] = min(q_values[position], q_values[position + 1])
    for index, q_value in zip(indexes, q_values):
        rows[index][q_field] = f"{q_value:.8g}"


def price_measures(horizon):
    return {
        "doge_directional": f"did_doge_directional_{horizon}m_pp",
        "doge_volatility": f"did_doge_volatility_{horizon}m_pp",
        "doge_minus_btc": f"did_doge_minus_btc_{horizon}m_pp",
    }


def activity_measures(horizon):
    return {
        f"{asset}_{label}_log_ratio": f"did_{asset}_{label}_log_ratio_{horizon}m"
        for asset in ASSETS
        for label in ACTIVITY_FIELDS.values()
    }


def make_summary(pairs, measures_for=price_measures, unit="pp"):
    """Summarize one family of measures; BH q-values are computed within it."""
    rows = []
    event_dates = pd.to_datetime(pairs["event_day_utc"])
    period_sets = {
        "all_dates": pairs,
        "2021": pairs.loc[event_dates.dt.year == 2021],
        "dec_2024_to_jan_2025": pairs.loc[
            (event_dates >= "2024-12-01") & (event_dates < "2025-02-01")
        ],
    }
    for period, period_rows in period_sets.items():
        for match_type, match_rows in period_rows.groupby("match_type", sort=False):
            for horizon in HORIZONS:
                for metric, column in measures_for(horizon).items():
                    valid = match_rows.dropna(subset=[column])
                    day_values = valid.groupby("event_day_utc")[column].mean()
                    rows.append(
                        {
                            "period": period,
                            "match_type": match_type,
                            "horizon_minutes": horizon,
                            "measure": metric,
                            "matched_pairs": int(valid.shape[0]),
                            "event_days": int(day_values.shape[0]),
                            f"mean_pair_difference_{unit}": f"{valid[column].mean():.8f}" if len(valid) else "",
                            f"median_pair_difference_{unit}": f"{valid[column].median():.8f}" if len(valid) else "",
                            f"mean_event_day_difference_{unit}": f"{day_values.mean():.8f}" if len(day_values) else "",
                            f"median_event_day_difference_{unit}": f"{day_values.median():.8f}" if len(day_values) else "",
                            "wilcoxon_event_day_p": f"{wilcoxon_p(day_values):.8g}",
                        }
                    )
    for period in period_sets:
        for match_type in pairs["match_type"].drop_duplicates():
            add_bh_qvalues(rows, "wilcoxon_event_day_p", "wilcoxon_event_day_q_bh", match_type, period)
    return pd.DataFrame(rows)


def main():
    matched = pd.read_csv(INPUT, dtype={"crypto_tweet_id": str, "control_tweet_id": str})
    matched = matched.loc[matched["match_type"].isin(MATCH_TYPES)].copy()
    for field in ("crypto_tweet_time_utc", "control_tweet_time_utc"):
        matched[field] = pd.to_datetime(matched[field], utc=True)
    required_days = set()
    for _, row in matched.iterrows():
        for field in ("crypto_tweet_time_utc", "control_tweet_time_utc"):
            timestamp = row[field]
            for horizon in HORIZONS:
                for offset in (-horizon, 0, horizon):
                    target = minute_open_before(timestamp, offset)
                    required_days.add(pd.to_datetime(target, unit="us", utc=True).strftime("%Y-%m-%d"))
    days = sorted(required_days)
    requests = [(symbol, day) for symbol in ASSETS.values() for day in days]
    day_data = {}
    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = [executor.submit(download_day, symbol, day) for symbol, day in requests]
        for index, future in enumerate(as_completed(futures), start=1):
            symbol, day, opens, closes, volumes, trades = future.result()
            day_data[(symbol, day)] = (opens, closes, volumes, trades)
            if index % 20 == 0 or index == len(futures):
                print(f"Downloaded {index}/{len(futures)} daily minute archives", flush=True)

    pair_rows = []
    for _, row in matched.iterrows():
        record = row.to_dict()
        event_time = row["crypto_tweet_time_utc"]
        control_time = row["control_tweet_time_utc"]
        day = row["event_day_utc"]
        for horizon in HORIZONS:
            output_measures = {}
            for prefix, timestamp in (("crypto", event_time), ("control", control_time)):
                for asset, symbol in ASSETS.items():
                    result = event_measures(day_data, symbol, timestamp, horizon)
                    for key, value in result.items():
                        record[f"{prefix}_{asset}_{key}_{horizon}m"] = (
                            value.strftime("%Y-%m-%d %H:%M:%S UTC") if isinstance(value, pd.Timestamp) else value
                        )
                    output_measures[(prefix, asset)] = result

            def relative(prefix, window):
                return (
                    output_measures[(prefix, "doge")][f"{window}_return_pct"]
                    - output_measures[(prefix, "btc")][f"{window}_return_pct"]
                )

            for metric in METRICS:
                if metric == "doge_directional":
                    event_diff = output_measures[("crypto", "doge")]["post_return_pct"] - output_measures[("crypto", "doge")]["pre_return_pct"]
                    control_diff = output_measures[("control", "doge")]["post_return_pct"] - output_measures[("control", "doge")]["pre_return_pct"]
                elif metric == "doge_volatility":
                    event_diff = abs(output_measures[("crypto", "doge")]["post_return_pct"]) - abs(output_measures[("crypto", "doge")]["pre_return_pct"])
                    control_diff = abs(output_measures[("control", "doge")]["post_return_pct"]) - abs(output_measures[("control", "doge")]["pre_return_pct"])
                else:
                    event_diff = relative("crypto", "post") - relative("crypto", "pre")
                    control_diff = relative("control", "post") - relative("control", "pre")
                if np.isfinite(event_diff) and np.isfinite(control_diff):
                    record[f"did_{metric}_{horizon}m_pp"] = event_diff - control_diff
                else:
                    record[f"did_{metric}_{horizon}m_pp"] = np.nan

        # Trading activity, appended after the price columns.
        for horizon in HORIZONS:
            ratios = {}
            for prefix, timestamp in (("crypto", event_time), ("control", control_time)):
                for asset, symbol in ASSETS.items():
                    pre, post = event_activity(day_data, symbol, timestamp, horizon)
                    for field, label in ACTIVITY_FIELDS.items():
                        record[f"{prefix}_{asset}_pre_{field}_{horizon}m"] = pre[field]
                        record[f"{prefix}_{asset}_post_{field}_{horizon}m"] = post[field]
                        ratio = log_ratio(post[field], pre[field])
                        record[f"{prefix}_{asset}_{label}_log_ratio_{horizon}m"] = ratio
                        ratios[(prefix, asset, label)] = ratio
            for asset in ASSETS:
                for label in ACTIVITY_FIELDS.values():
                    record[f"did_{asset}_{label}_log_ratio_{horizon}m"] = (
                        ratios[("crypto", asset, label)] - ratios[("control", asset, label)]
                    )
        pair_rows.append(record)

    pairs = pd.DataFrame(pair_rows)
    pairs.to_csv(PAIRS_OUTPUT, index=False, encoding="utf-8", float_format="%.12g")
    summary = make_summary(pairs)
    summary.to_csv(SUMMARY_OUTPUT, index=False, encoding="utf-8")
    activity_summary = make_summary(pairs, activity_measures, unit="log")
    activity_summary.to_csv(ACTIVITY_SUMMARY_OUTPUT, index=False, encoding="utf-8")
    for match_type, group in pairs.groupby("match_type"):
        print(f"{match_type}: {len(group)} matched pairs, {group.event_day_utc.nunique()} dates")
    print(f"Pre/post pair data: {PAIRS_OUTPUT}")
    print(f"Pre/post summary: {SUMMARY_OUTPUT}")
    print(f"Pre/post trading-activity summary: {ACTIVITY_SUMMARY_OUTPUT}")


if __name__ == "__main__":
    main()
