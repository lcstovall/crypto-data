"""Shared paper-figure style, matching the existing figures in data/figures/.

Usage:
    with paper_style.paper_rc():
        fig, ax = plt.subplots(figsize=paper_style.FIGSIZE)
        ...
        paper_style.style_axes(ax)
        paper_style.add_title(fig, "Title", "Subtitle with sample details")
        paper_style.save_figure(fig, "file_stem")
"""

from contextlib import contextmanager
from pathlib import Path

import matplotlib.pyplot as plt


OUT_DIR = Path(__file__).resolve().parent / "figures"
FIGSIZE = (7.2, 5.0)

# Same settings as plot_h1_2021_doge_event_study.py. Liberation Serif and Nimbus Roman
# have the same metrics as Times New Roman, for machines without it installed.
RC = {
    "font.family": "serif",
    "font.serif": ["Times New Roman", "Times", "Liberation Serif", "Nimbus Roman", "DejaVu Serif"],
    "font.size": 9,
    "axes.labelsize": 10,
    "axes.titlesize": 12,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "svg.fonttype": "none",
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
}

POINT = {"fmt": "o", "color": "#151515", "ecolor": "#444444", "elinewidth": 1.2, "capsize": 3.5, "markersize": 5.5, "zorder": 3}
ZERO_LINE = {"color": "#777777", "linewidth": 0.9, "linestyle": (0, (4, 3)), "zorder": 1}
HIGHLIGHT = "#151515"   # emphasized points (e.g. Dogecoin-tweet days)
BACKGROUND = "#c8c8c8"  # de-emphasized points


@contextmanager
def paper_rc():
    """Apply the paper style only inside the `with` block."""
    with plt.rc_context(RC):
        yield


def style_axes(ax, grid_axis="y"):
    if grid_axis:
        ax.grid(axis=grid_axis, color="#d9d9d9", linewidth=0.55)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.spines["left"].set_color("#666666")
    ax.spines["bottom"].set_color("#666666")


def add_title(fig, title, subtitle=None, x=0.14, title_y=0.935, subtitle_y=0.885, align="left"):
    """Title and gray subtitle above the plot. align="center" centers both over the figure."""
    if align == "center":
        x = 0.5
    fig.suptitle(title, x=x, y=title_y, ha=align, fontsize=12, fontweight="normal")
    if subtitle:
        fig.text(x, subtitle_y, subtitle, ha=align, va="top", fontsize=8.5, color="#444444")


def save_figure(fig, stem, tight=True):
    """Save as SVG and PDF (vector) and 600-dpi PNG under data/figures/.

    tight=True trims empty margins; use tight=False to keep the figure's own margins
    (for example, to keep side whitespace so a centered title looks centered).
    """
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    base = OUT_DIR / stem
    bbox = "tight" if tight else None
    svg_path = base.with_suffix(".svg")
    fig.savefig(svg_path, bbox_inches=bbox)
    svg_text = svg_path.read_text(encoding="utf-8")
    svg_path.write_text("\n".join(line.rstrip() for line in svg_text.splitlines()) + "\n", encoding="utf-8")
    fig.savefig(base.with_suffix(".pdf"), bbox_inches=bbox)
    fig.savefig(base.with_suffix(".png"), dpi=600, bbox_inches=bbox, facecolor="white")
    return base
