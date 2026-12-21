"""chronograph: an instrument to show things over a timescale.

"its really important information presented to me is readable"

"i actually liked the black dark first bright lines high contrast style"
"""

import collections
import datetime as dt

# 「[Opus 5.5] The page's own background shows through: nothing here paints one.」
TEXT, DIM, GRID = '#e5e5e5', '#a3a3a3', '#404040'
BAND, BANDTEXT = 'rgba(251,191,36,0.13)', '#fbbf24'
BRIGHT = ['#4ade80', '#f87171', '#60a5fa', '#e879f9', '#facc15', '#2dd4bf', '#fb923c', '#d4d4d4']

W, LEFT, RIGHT, TOP, PANEL, GAP, BOTTOM = 940, 160, 20, 52, 62, 26, 44
SCALES = (10, 20, 25, 50, 100, 150, 200, 250, 300, 400, 500, 750, 1000, 1500, 2000, 3000, 5000, 10000)


def nice(v):
    for n in SCALES:
        if v <= n:
            return n
    return v


def every(hours, fmt):
    """Time labels on each whole hour divisible by `hours`, as `fmt`."""
    def labels(t0, t1):
        t = dt.datetime.fromtimestamp(t0).replace(minute=0, second=0, microsecond=0)
        while t.hour % hours:
            t += dt.timedelta(hours=1)
        got = []
        while t.timestamp() <= t1:
            if t.timestamp() >= t0:
                got.append((t.timestamp(), t.strftime(fmt)))
            t += dt.timedelta(hours=hours)
        return got
    return labels


def chart(events, t0, t1, size, title, unit, labels, bands=(), marks=None, colours=None, order=()):
    """One panel a series, all on one scale, as an SVG string.

    events: (time, series, value), times in seconds since the epoch; a bin sums its values.
    bands: (from, to, label), shaded across every panel.
    marks: {series: (time, label)}, a dashed line in that series' panel.
    The bin still running at t1 is left out.
    """
    marks, colours = marks or {}, dict(colours or {})
    t1 = t1 - t1 % size
    t0 = t0 - t0 % size
    n = int((t1 - t0) // size)
    data = collections.defaultdict(collections.Counter)
    for t, series, value in events:
        if t0 <= t < t1:
            data[series][int((t - t0) // size)] += value
    names = [s for s in order if s in data] + sorted(s for s in data if s not in order)
    spare = iter(c for c in BRIGHT if c not in colours.values())
    for s in names:
        if s not in colours:
            colours[s] = next(spare, TEXT)
    top = nice(max([max(c.values(), default=0) for c in data.values()] + [1]))
    H = TOP + len(names) * (PANEL + GAP) + BOTTOM
    bottom = TOP + len(names) * (PANEL + GAP) - GAP
    X = lambda t: LEFT + (W - LEFT - RIGHT) * (t - t0) / (t1 - t0)
    out = [f"<text x='{LEFT}' y='20' font-size='15' font-family='sans-serif' font-weight='bold' fill='{TEXT}'>{title}</text>",
           f"<text x='{LEFT}' y='36' font-size='12' font-family='sans-serif' fill='{DIM}'>each panel: {unit}, 0 to {top}</text>"]
    for a, b, label in bands:
        a, b = max(a, t0), min(b, t1)
        if a < b:
            out.append(f"<rect x='{X(a):.1f}' y='{TOP}' width='{X(b) - X(a):.1f}' height='{bottom - TOP}' fill='{BAND}'/>")
            half = 3.2 * len(label)
            x = min(max((X(a) + X(b)) / 2, LEFT + half), W - RIGHT - half)
            out.append(f"<text x='{x:.1f}' y='{bottom + 32}' font-size='11' font-family='sans-serif' fill='{BANDTEXT}' text-anchor='middle'>{label}</text>")
    for k, s in enumerate(names):
        y0 = TOP + k * (PANEL + GAP)
        Y = lambda v: y0 + PANEL * (1 - v / top)
        out.append(f"<text x='8' y='{y0 + PANEL / 2 + 5:.1f}' font-size='14' font-family='sans-serif' font-weight='bold' fill='{colours[s]}'>{s}</text>")
        for v in (0, top):
            out.append(f"<line x1='{LEFT}' x2='{W - RIGHT}' y1='{Y(v):.1f}' y2='{Y(v):.1f}' stroke='{GRID}'/>")
            out.append(f"<text x='{LEFT - 6}' y='{Y(v) + 4:.1f}' font-size='11' font-family='monospace' fill='{DIM}' text-anchor='end'>{v}</text>")
        c = data[s]
        pts = ' '.join(f'{X(t0 + (j + 0.5) * size):.1f},{Y(c.get(j, 0)):.1f}' for j in range(n))
        out.append(f"<polyline fill='none' stroke='{colours[s]}' stroke-width='2.2' points='{pts}'/>")
        if s in marks and t0 <= marks[s][0] <= t1:
            x = X(marks[s][0])
            out.append(f"<line x1='{x:.1f}' x2='{x:.1f}' y1='{y0}' y2='{y0 + PANEL}' stroke='{TEXT}' stroke-dasharray='4 3'/>")
            out.append(f"<text x='{x - 4:.1f}' y='{y0 + 12}' font-size='11' font-family='sans-serif' fill='{TEXT}' text-anchor='end'>{marks[s][1]}</text>")
    for t, label in labels(t0, t1):
        out.append(f"<line x1='{X(t):.1f}' x2='{X(t):.1f}' y1='{bottom}' y2='{bottom + 5}' stroke='{DIM}'/>")
        out.append(f"<text x='{X(t):.1f}' y='{bottom + 18}' font-size='11' font-family='sans-serif' fill='{DIM}' text-anchor='middle'>{label}</text>")
    return f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {W} {H}' width='{W}' height='{H}'>" + ''.join(out) + '</svg>'


def panels(*args, **kwargs):
    """chart(), shown in the notebook."""
    from IPython.display import SVG, display
    display(SVG(chart(*args, **kwargs)))
