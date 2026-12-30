"""ChartForgeKit - zero-dependency SVG chart generation.

Bar, line, pie and donut charts as standalone SVG strings, with
"nice number" axis ticks, gridlines, legends and value labels.
Standard library only.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from html import escape as _esc
from typing import Iterable, Mapping, Sequence

__version__ = "1.0.0"
__all__ = [
    "DEFAULT_COLORS", "nice_ticks", "format_number", "bar_chart",
    "line_chart", "pie_chart", "render_spec", "parse_pairs", "main",
]

DEFAULT_COLORS = [
    "#4e79a7", "#f28e2b", "#e15759", "#76b7b2", "#59a14f",
    "#edc948", "#b07aa1", "#ff9da7", "#9c755f", "#bab0ac",
]


# ---------------------------------------------------------------- helpers
def format_number(value: float) -> str:
    """Compact label: 1200 -> '1,200', 0.30000004 -> '0.3', 1e6 -> '1M'."""
    v = float(value)
    if v == 0:
        return "0"
    av = abs(v)
    for suffix, scale in (("B", 1e9), ("M", 1e6), ("k", 1e3)):
        # keep 1,200 readable (abbreviate k only from 10k), but 2.5M not 2500k
        if av >= scale and (scale > 1e3 or av >= 10_000):
            text = f"{v / scale:.1f}".rstrip("0").rstrip(".")
            return text + suffix
    if av >= 100 or v == int(v):
        return f"{v:,.0f}" if av >= 1 else f"{v:g}"
    return f"{v:.4g}"


def nice_ticks(lo: float, hi: float, count: int = 5) -> list[float]:
    """Return ~count axis ticks at 1/2/5 x 10^n steps covering [lo, hi]."""
    if count < 2:
        raise ValueError("count must be >= 2")
    lo, hi = float(lo), float(hi)
    if not (math.isfinite(lo) and math.isfinite(hi)):
        raise ValueError("bounds must be finite")
    if lo > hi:
        lo, hi = hi, lo
    if lo == hi:
        lo, hi = lo - 1.0, hi + 1.0
    raw_step = (hi - lo) / (count - 1)
    magnitude = 10 ** math.floor(math.log10(raw_step))
    for mult in (1, 2, 5, 10):
        step = mult * magnitude
        if step >= raw_step:
            break
    start = math.floor(lo / step) * step
    end = math.ceil(hi / step) * step
    ticks, t = [], start
    while t <= end + step * 1e-9:
        ticks.append(round(t, 10))
        t += step
    return ticks


def _validate_series(labels, values, *, allow_negative=True):
    labels = [str(x) for x in labels]
    values = [float(v) for v in values]
    if not labels:
        raise ValueError("data must not be empty")
    if len(labels) != len(values):
        raise ValueError("labels and values must have the same length")
    if any(not math.isfinite(v) for v in values):
        raise ValueError("values must be finite numbers")
    if not allow_negative and any(v < 0 for v in values):
        raise ValueError("values must not be negative")
    return labels, values


def _check_size(width, height):
    if width < 120 or height < 120:
        raise ValueError("width and height must be at least 120")
    return int(width), int(height)


def _svg_open(width, height, title):
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" '
        f'height="{height}" viewBox="0 0 {width} {height}" role="img">',
        f"<title>{_esc(title)}</title>",
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<g font-family="sans-serif" font-size="12" fill="#333333">',
    ]
    if title:
        parts.append(
            f'<text x="{width / 2:.1f}" y="22" text-anchor="middle" '
            f'font-size="16" font-weight="bold">{_esc(title)}</text>')
    return parts


def _legend(parts, names, colors, x, y):
    for i, name in enumerate(names):
        ly = y + i * 18
        parts.append(
            f'<rect x="{x:.1f}" y="{ly - 10:.1f}" width="12" height="12" '
            f'fill="{colors[i % len(colors)]}"/>'
            f'<text x="{x + 17:.1f}" y="{ly:.1f}">{_esc(name)}</text>')


def _axes(parts, ticks, left, top, plot_w, plot_h, y_label=""):
    """Draw horizontal gridlines + y tick labels; return y-scale function."""
    lo, hi = ticks[0], ticks[-1]
    span = hi - lo or 1.0

    def y_of(v):
        return top + plot_h - (v - lo) / span * plot_h

    for t in ticks:
        y = y_of(t)
        parts.append(
            f'<line x1="{left:.1f}" y1="{y:.1f}" x2="{left + plot_w:.1f}" '
            f'y2="{y:.1f}" stroke="#dddddd" stroke-width="1"/>'
            f'<text x="{left - 6:.1f}" y="{y + 4:.1f}" '
            f'text-anchor="end">{_esc(format_number(t))}</text>')
    if lo < 0 < hi:  # emphasise the zero line
        y = y_of(0)
        parts.append(
            f'<line x1="{left:.1f}" y1="{y:.1f}" x2="{left + plot_w:.1f}" '
            f'y2="{y:.1f}" stroke="#999999" stroke-width="1.5"/>')
    if y_label:
        cy = top + plot_h / 2
        parts.append(
            f'<text x="16" y="{cy:.1f}" text-anchor="middle" '
            f'transform="rotate(-90 16 {cy:.1f})">{_esc(y_label)}</text>')
    return y_of


# ------------------------------------------------------------------- bar
def bar_chart(labels, values, title="", width=640, height=400,
              colors=None, show_values=True, y_label="") -> str:
    """Vertical bar chart; negative values hang below the zero line."""
    labels, values = _validate_series(labels, values)
    width, height = _check_size(width, height)
    colors = list(colors) if colors else DEFAULT_COLORS
    left, right, top, bottom = 64, 16, 40 if title else 16, 36
    plot_w, plot_h = width - left - right, height - top - bottom
    ticks = nice_ticks(min(0.0, min(values)), max(0.0, max(values)))
    parts = _svg_open(width, height, title)
    y_of = _axes(parts, ticks, left, top, plot_w, plot_h, y_label)
    slot = plot_w / len(values)
    bar_w = min(slot * 0.62, 72)
    zero_y = y_of(0) if ticks[0] <= 0 <= ticks[-1] else top + plot_h
    for i, (label, value) in enumerate(zip(labels, values)):
        cx = left + slot * i + slot / 2
        y = y_of(value)
        parts.append(
            f'<rect x="{cx - bar_w / 2:.1f}" y="{min(y, zero_y):.1f}" '
            f'width="{bar_w:.1f}" height="{abs(zero_y - y):.1f}" '
            f'fill="{colors[i % len(colors)]}"/>')
        if show_values:
            ly = y - 5 if value >= 0 else y + 14
            parts.append(
                f'<text x="{cx:.1f}" y="{ly:.1f}" text-anchor="middle">'
                f'{_esc(format_number(value))}</text>')
        parts.append(
            f'<text x="{cx:.1f}" y="{top + plot_h + 18:.1f}" '
            f'text-anchor="middle">{_esc(label)}</text>')
    parts += ["</g>", "</svg>"]
    return "\n".join(parts)


# ------------------------------------------------------------------ line
def line_chart(labels, series, title="", width=640, height=400,
               colors=None, markers=True, y_label="") -> str:
    """Line chart. ``series`` is a mapping name->values or a list of
    (name, values) pairs (a bare list of numbers is one unnamed series)."""
    labels = [str(x) for x in labels]
    if not labels:
        raise ValueError("labels must not be empty")
    if isinstance(series, Mapping):
        items = list(series.items())
    elif series and isinstance(series[0], (int, float)):
        items = [("", list(series))]
    else:
        items = [(str(n), list(v)) for n, v in series]
    if not items:
        raise ValueError("at least one series is required")
    cleaned = []
    for name, vals in items:
        _, vals = _validate_series(labels, vals)
        cleaned.append((name, vals))
    width, height = _check_size(width, height)
    colors = list(colors) if colors else DEFAULT_COLORS
    named = [n for n, _ in cleaned if n]
    left, top, bottom = 64, 40 if title else 16, 36
    right = 130 if len(named) > 1 else 16
    plot_w, plot_h = width - left - right, height - top - bottom
    all_vals = [v for _, vals in cleaned for v in vals]
    ticks = nice_ticks(min(all_vals), max(all_vals))
    parts = _svg_open(width, height, title)
    y_of = _axes(parts, ticks, left, top, plot_w, plot_h, y_label)
    n = len(labels)
    xs = [left + (plot_w / 2 if n == 1 else plot_w * i / (n - 1))
          for i in range(n)]
    for i, label in enumerate(labels):
        parts.append(
            f'<text x="{xs[i]:.1f}" y="{top + plot_h + 18:.1f}" '
            f'text-anchor="middle">{_esc(label)}</text>')
    for si, (name, vals) in enumerate(cleaned):
        color = colors[si % len(colors)]
        points = " ".join(f"{x:.1f},{y_of(v):.1f}" for x, v in zip(xs, vals))
        parts.append(
            f'<polyline points="{points}" fill="none" stroke="{color}" '
            f'stroke-width="2.5" stroke-linejoin="round"/>')
        if markers:
            for x, v in zip(xs, vals):
                parts.append(
                    f'<circle cx="{x:.1f}" cy="{y_of(v):.1f}" r="3.5" '
                    f'fill="{color}"/>')
    if len(named) > 1:
        _legend(parts, named, colors, left + plot_w + 14, top + 12)
    parts += ["</g>", "</svg>"]
    return "\n".join(parts)


# ------------------------------------------------------------------- pie
def pie_chart(labels, values, title="", width=640, height=400,
              colors=None, donut=False, show_percent=True) -> str:
    """Pie chart (or donut with ``donut=True``) with a legend."""
    labels, values = _validate_series(labels, values, allow_negative=False)
    total = sum(values)
    if total <= 0:
        raise ValueError("values must sum to a positive total")
    width, height = _check_size(width, height)
    colors = list(colors) if colors else DEFAULT_COLORS
    top = 40 if title else 16
    cx = (width - 150) / 2
    cy = top + (height - top - 16) / 2
    radius = min(cx, (height - top - 16) / 2) - 8
    inner = radius * 0.55 if donut else 0.0
    parts = _svg_open(width, height, title)
    nonzero = [(l, v) for l, v in zip(labels, values) if v > 0]
    if len(nonzero) == 1:
        color = colors[labels.index(nonzero[0][0]) % len(colors)]
        if donut:
            parts.append(
                f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{(radius + inner) / 2:.1f}" '
                f'fill="none" stroke="{color}" stroke-width="{radius - inner:.1f}"/>')
        else:
            parts.append(
                f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{radius:.1f}" '
                f'fill="{color}"/>')
    else:
        angle = -math.pi / 2
        for i, value in enumerate(values):
            if value == 0:
                continue
            sweep = value / total * 2 * math.pi
            a0, a1 = angle, angle + sweep
            angle = a1
            x0, y0 = cx + radius * math.cos(a0), cy + radius * math.sin(a0)
            x1, y1 = cx + radius * math.cos(a1), cy + radius * math.sin(a1)
            large = 1 if sweep > math.pi else 0
            color = colors[i % len(colors)]
            if donut:
                ix0 = cx + inner * math.cos(a0)
                iy0 = cy + inner * math.sin(a0)
                ix1 = cx + inner * math.cos(a1)
                iy1 = cy + inner * math.sin(a1)
                path = (f"M {x0:.2f} {y0:.2f} A {radius:.2f} {radius:.2f} 0 "
                        f"{large} 1 {x1:.2f} {y1:.2f} L {ix1:.2f} {iy1:.2f} "
                        f"A {inner:.2f} {inner:.2f} 0 {large} 0 "
                        f"{ix0:.2f} {iy0:.2f} Z")
            else:
                path = (f"M {cx:.2f} {cy:.2f} L {x0:.2f} {y0:.2f} "
                        f"A {radius:.2f} {radius:.2f} 0 {large} 1 "
                        f"{x1:.2f} {y1:.2f} Z")
            parts.append(f'<path d="{path}" fill="{color}" '
                         f'stroke="#ffffff" stroke-width="1.5"/>')
            if show_percent and sweep > 0.18:
                mid = (a0 + a1) / 2
                r_lab = (radius + inner) / 2 if donut else radius * 0.68
                lx, ly = cx + r_lab * math.cos(mid), cy + r_lab * math.sin(mid)
                parts.append(
                    f'<text x="{lx:.1f}" y="{ly + 4:.1f}" text-anchor="middle" '
                    f'fill="#ffffff" font-weight="bold">'
                    f'{value / total * 100:.1f}%</text>')
    legend_names = [
        f"{label} ({format_number(value)})" if not show_percent
        else f"{label} {value / total * 100:.1f}%"
        for label, value in zip(labels, values)]
    _legend(parts, legend_names, colors, width - 140, top + 14)
    parts += ["</g>", "</svg>"]
    return "\n".join(parts)


# -------------------------------------------------------------------- CLI
def parse_pairs(text: str) -> tuple[list[str], list[float]]:
    """Parse 'Apples:10, Pears:6' into (labels, values)."""
    labels, values = [], []
    for chunk in text.split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        if ":" not in chunk:
            raise ValueError(f"expected label:value, got {chunk!r}")
        label, _, raw = chunk.rpartition(":")
        labels.append(label.strip())
        try:
            values.append(float(raw))
        except ValueError:
            raise ValueError(f"not a number: {raw!r}") from None
    if not labels:
        raise ValueError("no data given")
    return labels, values


def render_spec(spec: Mapping) -> str:
    """Render a JSON-style spec dict: {type, title, labels, values|series}."""
    kind = str(spec.get("type", "bar")).lower()
    common = dict(title=spec.get("title", ""),
                  width=spec.get("width", 640), height=spec.get("height", 400))
    if kind == "bar":
        return bar_chart(spec["labels"], spec["values"],
                         y_label=spec.get("y_label", ""), **common)
    if kind == "line":
        series = spec.get("series", spec.get("values"))
        return line_chart(spec["labels"], series,
                          y_label=spec.get("y_label", ""), **common)
    if kind in ("pie", "donut"):
        return pie_chart(spec["labels"], spec["values"],
                         donut=kind == "donut" or bool(spec.get("donut")),
                         **common)
    raise ValueError(f"unknown chart type: {kind!r}")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="chartforgekit",
        description="Generate bar/line/pie SVG charts (zero dependencies).")
    parser.add_argument("type", choices=["bar", "line", "pie", "donut"],
                        nargs="?", default="bar")
    parser.add_argument("--data", help="label:value pairs, e.g. 'A:10,B:6'")
    parser.add_argument("--series", action="append", default=[],
                        help="line only: 'Name=1,2,3' (repeatable)")
    parser.add_argument("--labels", help="line only: comma-separated labels")
    parser.add_argument("--json", help="JSON spec file ('-' for stdin)")
    parser.add_argument("--title", default="")
    parser.add_argument("--width", type=int, default=640)
    parser.add_argument("--height", type=int, default=400)
    parser.add_argument("--y-label", default="")
    parser.add_argument("-o", "--output", help="output file (default stdout)")
    parser.add_argument("--version", action="version",
                        version=f"chartforgekit {__version__}")
    args = parser.parse_args(argv)
    try:
        if args.json:
            raw = sys.stdin.read() if args.json == "-" else \
                open(args.json, encoding="utf-8").read()
            svg = render_spec(json.loads(raw))
        elif args.type == "line" and args.series:
            series = {}
            for item in args.series:
                name, _, nums = item.partition("=")
                series[name.strip()] = [float(x) for x in nums.split(",")]
            count = len(next(iter(series.values())))
            labels = ([x.strip() for x in args.labels.split(",")]
                      if args.labels else [str(i + 1) for i in range(count)])
            svg = line_chart(labels, series, title=args.title,
                             width=args.width, height=args.height,
                             y_label=args.y_label)
        elif args.data:
            labels, values = parse_pairs(args.data)
            if args.type == "bar":
                svg = bar_chart(labels, values, title=args.title,
                                width=args.width, height=args.height,
                                y_label=args.y_label)
            elif args.type == "line":
                svg = line_chart(labels, values, title=args.title,
                                 width=args.width, height=args.height,
                                 y_label=args.y_label)
            else:
                svg = pie_chart(labels, values, title=args.title,
                                width=args.width, height=args.height,
                                donut=args.type == "donut")
        else:
            parser.error("give --data, --series, or --json")
    except (ValueError, KeyError, OSError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(svg + "\n")
    else:
        print(svg)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
