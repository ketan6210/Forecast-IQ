"""Minimal dependency-free SVG charts for the experiment reports.

Static figures embedded in Markdown. Colors follow a validated categorical order
(blue, orange, aqua); actuals are drawn in neutral ink. Every mark carries a
<title> so viewers that render SVG natively show a hover tooltip.
"""
from __future__ import annotations

import math
from html import escape
from pathlib import Path

INK = "#191919"
MUTED = "#666666"
GRID = "#e6e6e6"
SURFACE = "#ffffff"
NEUTRAL = "#8c8c8c"
SERIES = ["#257de0", "#f47230", "#00b894"]
BAND = "#257de0"
FONT = "font-family='-apple-system,Segoe UI,Helvetica,Arial,sans-serif'"


def nice_ticks(lo: float, hi: float, count: int = 5) -> list[float]:
    if hi <= lo:
        hi = lo + 1
    raw = (hi - lo) / count
    mag = 10 ** math.floor(math.log10(raw))
    step = min((m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw), default=raw)
    start = math.floor(lo / step) * step
    ticks, t = [], start
    while t <= hi + step * 1e-9:
        ticks.append(round(t, 10))
        t += step
    return ticks


def fmt(v: float) -> str:
    if abs(v) >= 1000:
        return f"{v:,.0f}"
    if float(v).is_integer():
        return f"{int(v)}"
    return f"{v:.2f}".rstrip("0").rstrip(".")


class Chart:
    def __init__(self, title: str, subtitle: str = "", width: int = 760, height: int = 340,
                 xlabel: str = "", ylabel: str = ""):
        self.title, self.subtitle = title, subtitle
        self.w, self.h = width, height
        self.xlabel, self.ylabel = xlabel, ylabel
        # Top margin reserves a legend row under the title/subtitle.
        self.m = dict(l=58, r=24, t=88 if subtitle else 70, b=52 if xlabel else 36)
        self.body: list[str] = []
        self.legend: list[tuple[str, str, str]] = []  # (label, color, kind)

    # scales -----------------------------------------------------------------
    def set_scales(self, xlo, xhi, ylo, yhi, yticks=None, xticks=None, xticklabels=None):
        self.xlo, self.xhi = xlo, xhi
        self.yticks = yticks or nice_ticks(ylo, yhi)
        self.ylo, self.yhi = min(self.yticks[0], ylo), max(self.yticks[-1], yhi)
        self.xticks, self.xticklabels = xticks, xticklabels

    def x(self, v):
        span = (self.xhi - self.xlo) or 1
        return self.m["l"] + (v - self.xlo) / span * (self.w - self.m["l"] - self.m["r"])

    def y(self, v):
        span = (self.yhi - self.ylo) or 1
        return self.h - self.m["b"] - (v - self.ylo) / span * (self.h - self.m["t"] - self.m["b"])

    # marks ------------------------------------------------------------------
    def line(self, xs, ys, color, label=None, width=2, dash=None, tips=None):
        pts = " ".join(f"{self.x(a):.1f},{self.y(b):.1f}" for a, b in zip(xs, ys))
        d = f" stroke-dasharray='{dash}'" if dash else ""
        self.body.append(f"<polyline points='{pts}' fill='none' stroke='{color}' stroke-width='{width}'"
                         f" stroke-linejoin='round' stroke-linecap='round'{d}/>")
        if tips:
            for a, b, t in zip(xs, ys, tips):
                self.body.append(f"<circle cx='{self.x(a):.1f}' cy='{self.y(b):.1f}' r='6' fill='transparent'>"
                                 f"<title>{escape(t)}</title></circle>")
        if label:
            self.legend.append((label, color, "dash" if dash else "line"))

    def band(self, xs, lo, hi, color=BAND, label=None, opacity=0.14):
        top = [f"{self.x(a):.1f},{self.y(b):.1f}" for a, b in zip(xs, hi)]
        bot = [f"{self.x(a):.1f},{self.y(b):.1f}" for a, b in zip(reversed(xs), reversed(lo))]
        self.body.append(f"<polygon points='{' '.join(top + bot)}' fill='{color}' fill-opacity='{opacity}' stroke='none'/>")
        if label:
            self.legend.append((label, color, "band"))

    def dots(self, xs, ys, color, label=None, r=3, tips=None):
        for i, (a, b) in enumerate(zip(xs, ys)):
            t = f"<title>{escape(tips[i])}</title>" if tips else ""
            self.body.append(f"<circle cx='{self.x(a):.1f}' cy='{self.y(b):.1f}' r='{r}' fill='{color}'"
                             f" stroke='{SURFACE}' stroke-width='1'>{t}</circle>")
        if label:
            self.legend.append((label, color, "dot"))

    def bars(self, xs, ys, color, width, label=None, tips=None, offset=0.0):
        base = self.y(max(self.ylo, 0))
        for i, (a, b) in enumerate(zip(xs, ys)):
            x0 = self.x(a + offset - width / 2) + 1
            x1 = self.x(a + offset + width / 2) - 1
            top = self.y(b)
            y0, hgt = min(top, base), abs(base - top)
            r = min(4, hgt / 2, (x1 - x0) / 2)
            t = f"<title>{escape(tips[i])}</title>" if tips else ""
            # rounded data-end, square baseline
            if b >= 0:
                path = (f"M{x0:.1f},{base:.1f} V{y0 + r:.1f} Q{x0:.1f},{y0:.1f} {x0 + r:.1f},{y0:.1f}"
                        f" H{x1 - r:.1f} Q{x1:.1f},{y0:.1f} {x1:.1f},{y0 + r:.1f} V{base:.1f} Z")
            else:
                yb = y0 + hgt
                path = (f"M{x0:.1f},{base:.1f} V{yb - r:.1f} Q{x0:.1f},{yb:.1f} {x0 + r:.1f},{yb:.1f}"
                        f" H{x1 - r:.1f} Q{x1:.1f},{yb:.1f} {x1:.1f},{yb - r:.1f} V{base:.1f} Z")
            self.body.append(f"<path d='{path}' fill='{color}'>{t}</path>")
        if label:
            self.legend.append((label, color, "bar"))

    def errorbars(self, xs, lo, hi, color=INK, offset=0.0):
        for a, l, h in zip(xs, lo, hi):
            cx = self.x(a + offset)
            self.body.append(f"<line x1='{cx:.1f}' x2='{cx:.1f}' y1='{self.y(l):.1f}' y2='{self.y(h):.1f}'"
                             f" stroke='{color}' stroke-width='1.5'/>")

    def hline(self, v, color=MUTED, dash="4 3", label=None, width=1.5):
        self.body.append(f"<line x1='{self.m['l']}' x2='{self.w - self.m['r']}' y1='{self.y(v):.1f}' y2='{self.y(v):.1f}'"
                         f" stroke='{color}' stroke-width='{width}' stroke-dasharray='{dash}'/>")
        if label:
            self.legend.append((label, color, "dash"))

    def vspan(self, x0, x1, text=""):
        self.body.insert(0, f"<rect x='{self.x(x0):.1f}' y='{self.m['t']}' width='{self.x(x1) - self.x(x0):.1f}'"
                            f" height='{self.h - self.m['t'] - self.m['b']}' fill='#f3f3f3'/>")
        if text:
            self.body.append(f"<text x='{self.x(x0) + 6:.1f}' y='{self.m['t'] + 14}' font-size='11' fill='{MUTED}' {FONT}>{escape(text)}</text>")

    def text(self, xv, yv, s, anchor="start", size=11, color=MUTED, dy=0):
        self.body.append(f"<text x='{self.x(xv):.1f}' y='{self.y(yv) + dy:.1f}' font-size='{size}' fill='{color}'"
                         f" text-anchor='{anchor}' {FONT}>{escape(s)}</text>")

    # render -----------------------------------------------------------------
    def render(self) -> str:
        m, w, h = self.m, self.w, self.h
        out = [f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {w} {h}' width='{w}' height='{h}' role='img'"
               f" aria-label='{escape(self.title)}'>",
               f"<rect width='{w}' height='{h}' fill='{SURFACE}'/>",
               f"<text x='{m['l']}' y='22' font-size='15' font-weight='600' fill='{INK}' {FONT}>{escape(self.title)}</text>"]
        if self.subtitle:
            out.append(f"<text x='{m['l']}' y='40' font-size='12' fill='{MUTED}' {FONT}>{escape(self.subtitle)}</text>")
        for t in self.yticks:
            yy = self.y(t)
            out.append(f"<line x1='{m['l']}' x2='{w - m['r']}' y1='{yy:.1f}' y2='{yy:.1f}' stroke='{GRID}' stroke-width='1'/>")
            out.append(f"<text x='{m['l'] - 8}' y='{yy + 4:.1f}' font-size='11' fill='{MUTED}' text-anchor='end' {FONT}>{fmt(t)}</text>")
        if self.xticks is not None:
            labels = self.xticklabels or [fmt(t) for t in self.xticks]
            for t, lab in zip(self.xticks, labels):
                out.append(f"<text x='{self.x(t):.1f}' y='{h - m['b'] + 16}' font-size='11' fill='{MUTED}' text-anchor='middle' {FONT}>{escape(lab)}</text>")
        out.append(f"<line x1='{m['l']}' x2='{w - m['r']}' y1='{self.y(max(self.ylo, 0)):.1f}' y2='{self.y(max(self.ylo, 0)):.1f}' stroke='{MUTED}' stroke-width='1'/>")
        if self.xlabel:
            out.append(f"<text x='{(m['l'] + w - m['r']) / 2:.1f}' y='{h - 10}' font-size='12' fill='{MUTED}' text-anchor='middle' {FONT}>{escape(self.xlabel)}</text>")
        if self.ylabel:
            out.append(f"<text transform='translate(14,{(m['t'] + h - m['b']) / 2:.1f}) rotate(-90)' font-size='12' fill='{MUTED}' text-anchor='middle' {FONT}>{escape(self.ylabel)}</text>")
        out += self.body
        if len(self.legend) >= 2:
            items, x0 = [], m["l"]
            for label, color, kind in self.legend:
                items.append((x0, label, color, kind))
                x0 += int(6.4 * len(label)) + 40
            ly = m["t"] - 18
            for x0, label, color, kind in items:
                if kind in ("line", "dash"):
                    dash = " stroke-dasharray='4 3'" if kind == "dash" else ""
                    out.append(f"<line x1='{x0}' x2='{x0 + 16}' y1='{ly - 4}' y2='{ly - 4}' stroke='{color}' stroke-width='2'{dash}/>")
                elif kind == "band":
                    out.append(f"<rect x='{x0}' y='{ly - 10}' width='16' height='12' fill='{color}' fill-opacity='0.18'/>")
                else:
                    out.append(f"<rect x='{x0 + 3}' y='{ly - 9}' width='10' height='10' rx='2' fill='{color}'/>")
                out.append(f"<text x='{x0 + 21}' y='{ly}' font-size='11' fill='{INK}' {FONT}>{escape(label)}</text>")
        out.append("</svg>")
        return "\n".join(out)

    def save(self, path: Path) -> None:
        Path(path).write_text(self.render())
