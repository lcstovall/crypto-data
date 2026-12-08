#!/usr/bin/env python3
"""Build reproducible SVG figures for the tweet/crypto return analysis.

Uses only the Python standard library so the figures can be regenerated without
an additional plotting package. The scatter data follow the exact grouping used
by analyze_minute_windows.py: mean sentiment per unique price window and the
first observed return for that window.
"""

import csv
import html
import math
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "figures"
TWEETS = ROOT / "data" / "processed" / "tweet_minute_price_changes.csv"
SUMMARY = ROOT / "data" / "processed" / "minute_window_correlation_summary.csv"


def esc(value):
    return html.escape(str(value), quote=True)


def text(x, y, value, size=14, color="#263238", weight="normal", anchor="start"):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="Arial, sans-serif" '
            f'font-size="{size}" fill="{color}" font-weight="{weight}" '
            f'text-anchor="{anchor}">{esc(value)}</text>')


def svg_start(width, height, title, subtitle):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
            '<rect width="100%" height="100%" fill="white"/>',
            text(62, 45, title, 22, "#17252a", "bold"),
            text(62, 72, subtitle, 13, "#52636a")]


def save_svg(name, parts):
    parts.append("</svg>")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text("\n".join(parts), encoding="utf-8")


def pearson(xs, ys):
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    numerator = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    dy = math.sqrt(sum((y - my) ** 2 for y in ys))
    return numerator / (dx * dy)


def load_best_scatter():
    # coin_indicator 1 or 3 means the tweet matched Bitcoin terms.
    grouped = defaultdict(lambda: [0.0, 0.0, None])
    with TWEETS.open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if row["coin_indicator"] not in {"1", "3"}:
                continue
            sentiment = row.get("sentiment_compound", "")
            start, end = row.get("doge_start_candle_open_utc", ""), row.get("doge_candle_open_5m_utc", "")
            change = row.get("doge_change_5m_pct", "")
            if not sentiment or not start or not end or not change:
                continue
            key = (start, end)
            bucket = grouped[key]
            bucket[0] += float(sentiment)
            bucket[1] += 1
            if bucket[2] is None:
                bucket[2] = float(change)
    points = [(total / n, change) for total, n, change in grouped.values() if change is not None]
    return sorted(points)


def load_summary():
    rows = {}
    with SUMMARY.open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            rows[(row["scope"], int(row["window_minutes"]), row["asset"])] = row
    return rows


def strongest_figure(rows):
    width, height = 1080, 690
    p = svg_start(width, height,
                  "Largest raw subgroup correlation: exploratory",
                  "Bitcoin-mention tweets vs. Dogecoin return over the next 5 minutes")
    x0, y0, pw, ph = 115, 125, 740, 440
    xs, ys = [a for a, _ in rows], [b for _, b in rows]
    xmin, xmax = min(-1.0, min(xs)), max(1.0, max(xs))
    # Include every observation; use symmetric limits to keep zero interpretable.
    ybound = max(abs(min(ys)), abs(max(ys))) * 1.08
    ymin, ymax = -ybound, ybound
    sx = lambda x: x0 + (x - xmin) / (xmax - xmin) * pw
    sy = lambda y: y0 + (ymax - y) / (ymax - ymin) * ph
    for i in range(5):
        x = xmin + i * (xmax - xmin) / 4
        X = sx(x)
        p.append(f'<line x1="{X:.1f}" y1="{y0}" x2="{X:.1f}" y2="{y0+ph}" stroke="#e4e9eb"/>')
        p.append(text(X, y0 + ph + 24, f"{x:.1f}", 12, "#52636a", anchor="middle"))
    for i in range(5):
        y = ymin + i * (ymax - ymin) / 4
        Y = sy(y)
        p.append(f'<line x1="{x0}" y1="{Y:.1f}" x2="{x0+pw}" y2="{Y:.1f}" stroke="#e4e9eb"/>')
        p.append(text(x0 - 12, Y + 4, f"{y:.2f}%", 12, "#52636a", anchor="end"))
    # Zero reference and least-squares line.
    p.append(f'<line x1="{x0}" y1="{sy(0):.1f}" x2="{x0+pw}" y2="{sy(0):.1f}" stroke="#7e8c91" stroke-dasharray="5 5"/>')
    mx, my = sum(xs)/len(xs), sum(ys)/len(ys)
    r = pearson(xs, ys)
    sd_x = math.sqrt(sum((x-mx)**2 for x in xs))
    sd_y = math.sqrt(sum((y-my)**2 for y in ys))
    slope = r * sd_y / sd_x
    intercept = my - slope * mx
    p.append(f'<line x1="{sx(xmin):.1f}" y1="{sy(intercept+slope*xmin):.1f}" x2="{sx(xmax):.1f}" y2="{sy(intercept+slope*xmax):.1f}" stroke="#d4553d" stroke-width="2.5"/>')
    for x, y in rows:
        p.append(f'<circle cx="{sx(x):.2f}" cy="{sy(y):.2f}" r="5" fill="#2878a5" fill-opacity="0.72" stroke="white" stroke-width="0.8"/>')
    p.append(f'<rect x="{x0}" y="{y0}" width="{pw}" height="{ph}" fill="none" stroke="#8a989d"/>')
    p.append(text(x0 + pw/2, y0 + ph + 55, "Mean VADER sentiment score for tweets in price window", 14, anchor="middle"))
    p.append(f'<text x="28" y="{y0+ph/2}" transform="rotate(-90 28 {y0+ph/2})" font-family="Arial, sans-serif" font-size="14" fill="#263238" text-anchor="middle">DOGE return after tweet (%)</text>')
    # Summary card.
    p.append('<rect x="885" y="138" width="158" height="175" rx="8" fill="#f3f7f8" stroke="#d7e0e3"/>')
    p.append(text(905, 169, f"r = {r:.3f}", 20, "#17252a", "bold"))
    p.append(text(905, 198, "raw p = 0.029", 13))
    p.append(text(905, 222, "BH q = 0.836", 13))
    p.append(text(905, 246, f"n = {len(rows)} windows", 13))
    p.append(text(62, 625, "Exploratory only: largest of 32 tested scope × horizon × asset correlations; not significant after multiple-test correction.", 13, "#8d3b2d", "bold"))
    p.append(text(62, 650, "Each dot is one unique price window; duplicates were averaged for sentiment. All observations are shown.", 12, "#52636a"))
    save_svg("strongest_raw_subgroup_correlation.svg", p)


def general_figure(summary):
    width, height = 1080, 650
    p = svg_start(width, height,
                  "General case: short-window correlations are near zero",
                  "Pearson correlation of tweet sentiment with post-tweet BTC/DOGE returns")
    x0, y0, pw, ph = 115, 125, 840, 390
    ymin, ymax = -0.04, 0.04
    sx = lambda x: x0 + (x - 5) / (60 - 5) * pw
    sy = lambda y: y0 + (ymax - y) / (ymax - ymin) * ph
    for y in [-.04, -.02, 0, .02, .04]:
        Y = sy(y)
        p.append(f'<line x1="{x0}" y1="{Y:.1f}" x2="{x0+pw}" y2="{Y:.1f}" stroke="{"#87969b" if y == 0 else "#e4e9eb"}" stroke-dasharray="{"5 5" if y == 0 else "none"}"/>')
        p.append(text(x0 - 12, Y+4, f"{y:.2f}", 12, "#52636a", anchor="end"))
    horizons = [5, 15, 30, 60]
    series = [
        ("all_tweets", "BTC", "#2673a6", "circle", "All tweets · BTC"),
        ("all_tweets", "DOGE", "#df7b27", "square", "All tweets · DOGE"),
        ("crypto_related_tweets", "BTC", "#44966e", "triangle", "Crypto-related · BTC"),
        ("crypto_related_tweets", "DOGE", "#a34c9e", "diamond", "Crypto-related · DOGE"),
    ]
    for scope, asset, color, marker, label in series:
        vals = [float(summary[(scope, h, asset)]["pearson_r"]) for h in horizons]
        coords = [(sx(h), sy(r)) for h, r in zip(horizons, vals)]
        p.append('<polyline points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in coords) + f'" fill="none" stroke="{color}" stroke-width="2.5"/>')
        for x, y in coords:
            if marker == "circle":
                p.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5.5" fill="{color}" stroke="white" stroke-width="1"/>')
            elif marker == "square":
                p.append(f'<rect x="{x-5:.1f}" y="{y-5:.1f}" width="10" height="10" fill="{color}" stroke="white"/>')
            elif marker == "triangle":
                p.append(f'<path d="M{x:.1f},{y-6:.1f} L{x+6:.1f},{y+5:.1f} L{x-6:.1f},{y+5:.1f} Z" fill="{color}" stroke="white"/>')
            else:
                p.append(f'<path d="M{x:.1f},{y-6:.1f} L{x+6:.1f},{y:.1f} L{x:.1f},{y+6:.1f} L{x-6:.1f},{y:.1f} Z" fill="{color}" stroke="white"/>')
    for h in horizons:
        p.append(text(sx(h), y0+ph+25, str(h), 12, "#52636a", anchor="middle"))
    p.append(f'<rect x="{x0}" y="{y0}" width="{pw}" height="{ph}" fill="none" stroke="#8a989d"/>')
    p.append(text(x0+pw/2, y0+ph+53, "Return horizon after tweet (minutes)", 14, anchor="middle"))
    p.append(f'<text x="28" y="{y0+ph/2}" transform="rotate(-90 28 {y0+ph/2})" font-family="Arial, sans-serif" font-size="14" fill="#263238" text-anchor="middle">Pearson r: sentiment vs. return</text>')
    # Legend, in two columns.
    legend = [("#2673a6", "circle", "All tweets · BTC"), ("#df7b27", "square", "All tweets · DOGE"),
              ("#44966e", "triangle", "Crypto-related · BTC"), ("#a34c9e", "diamond", "Crypto-related · DOGE")]
    for i, (color, marker, label) in enumerate(legend):
        col, row = i % 2, i // 2
        lx, ly = 145 + col * 350, 575 + row * 25
        if marker == "circle": p.append(f'<circle cx="{lx}" cy="{ly-4}" r="5" fill="{color}"/>')
        elif marker == "square": p.append(f'<rect x="{lx-5}" y="{ly-9}" width="10" height="10" fill="{color}"/>')
        elif marker == "triangle": p.append(f'<path d="M{lx},{ly-10} L{lx+6},{ly} L{lx-6},{ly} Z" fill="{color}"/>')
        else: p.append(f'<path d="M{lx},{ly-10} L{lx+6},{ly-4} L{lx},{ly+2} L{lx-6},{ly-4} Z" fill="{color}"/>')
        p.append(text(lx+13, ly, label, 13))
    p.append(text(62, 635, "All four scopes × horizons remain nonsignificant after Benjamini–Hochberg correction; correlations are descriptive, not causal.", 12, "#52636a"))
    save_svg("general_short_window_correlations.svg", p)


def main():
    scatter = load_best_scatter()
    if len(scatter) != 55:
        raise ValueError(f"Expected 55 Bitcoin-mention price windows, got {len(scatter)}")
    summary = load_summary()
    strongest_figure(scatter)
    general_figure(summary)
    print(f"Wrote figures to {OUT}; exploratory scatter contains {len(scatter)} unique price windows.")


if __name__ == "__main__":
    main()
