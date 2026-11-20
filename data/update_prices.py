#!/usr/bin/env python3
"""Download supplemental hourly Binance spot candles after the bundled snapshot."""

import csv
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parent
RAW = ROOT / "raw"
API = "https://data-api.binance.vision/api/v3/klines"
START_MS = int(datetime(2023, 10, 20, tzinfo=timezone.utc).timestamp() * 1000)
INTERVAL_MS = 60 * 60 * 1000
LIMIT = 1000


def request_page(symbol, start_ms):
    params = urlencode({"symbol": symbol, "interval": "1h", "startTime": start_ms, "limit": LIMIT})
    request = Request(f"{API}?{params}", headers={"User-Agent": "musk-crypto-analysis/1.0"})
    for attempt in range(6):
        try:
            with urlopen(request, timeout=45) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            if exc.code not in (418, 429, 500, 502, 503, 504) or attempt == 5:
                raise
            time.sleep(min(2 ** attempt, 30))
        except (URLError, TimeoutError):
            if attempt == 5:
                raise
            time.sleep(min(2 ** attempt, 30))


def download(symbol, base_path, volume_name):
    base_header = next(csv.reader(base_path.open("r", newline="", encoding="utf-8-sig")))
    extension_path = RAW / f"Binance_{symbol}_2023-10-20_to_latest.csv"
    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    cursor = START_MS
    rows = []
    while True:
        page = request_page(symbol, cursor)
        if not page:
            break
        for candle in page:
            open_ms = int(candle[0])
            # Exclude the active (not-yet-closed) candle.
            if open_ms + INTERVAL_MS > now_ms:
                continue
            rows.append({
                "Date": datetime.fromtimestamp(open_ms / 1000, timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
                "Symbol": symbol,
                "Open": candle[1],
                "High": candle[2],
                "Low": candle[3],
                "Close": candle[4],
                volume_name: candle[5],
                "Volume USDT": candle[7],
                "tradecount": candle[8],
            })
        last_open = int(page[-1][0])
        if len(page) < LIMIT:
            break
        cursor = last_open + INTERVAL_MS

    # Keep the schema used by the original snapshot; write only columns in that file.
    with extension_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=base_header)
        writer.writeheader()
        writer.writerows(rows)
    last = rows[-1]["Date"] if rows else "none"
    print(f"{symbol}: {len(rows)} closed hourly candles through {last} UTC -> {extension_path.name}")


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    download("BTCUSDT", RAW / "Binance_BTCUSDT.csv", "Volume BTC")
    download("DOGEUSDT", RAW / "Binance_DOGEUSDT.csv", "Volume DOGE")


if __name__ == "__main__":
    main()
