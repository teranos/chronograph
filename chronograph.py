"""chronograph: an instrument to show things over a timescale.

"its really important information presented to me is readable"

"i actually liked the black dark first bright lines high contrast style"
"""

import bisect
import collections
import datetime as dt
from xml.sax.saxutils import escape

# 「[Opus 5.5] The page's own background shows through: nothing here paints one.」
TEXT, DIM, GRID = '#e5e5e5', '#a3a3a3', '#404040'
BAND, BANDTEXT = '251,191,36', '#fbbf24'
# "very short can be drawn brighter as it get's more granular and to line lenght"
SHADE, BRIGHTEST, SHORT = 0.13, 0.6, 0.1
BRIGHT = ['#4ade80', '#f87171', '#60a5fa', '#e879f9', '#facc15', '#2dd4bf', '#fb923c', '#d4d4d4']

W, LEFT, RIGHT, TOP, PANEL, GAP, BOTTOM = 940, 160, 20, 52, 62, 26, 44
# 「[Fable 5.2] The room a row of the legend takes under the time labels, and how many steps a colour that runs from one to another is drawn in.」
LEGEND, RUN = 16, 30
SCALES = (10, 20, 25, 50, 100, 150, 200, 250, 300, 400, 500, 750, 1000, 1500, 2000, 3000, 5000, 10000)


def shade(part):
    """How bright a band is that covers `part` of the line: brighter the shorter it is than SHORT."""
    return min(BRIGHTEST, SHADE * max(1, (SHORT / part) ** 0.5))


def nice(v):
    for n in SCALES:
        if v <= n:
            return n
    return v


def floor(t, size):
    """The start of the bin of `size` seconds that holds t, on the local clock."""
    off = dt.datetime.fromtimestamp(t).astimezone().utcoffset().total_seconds()
    return t - (t + off) % size


def starts(t0, t1, size):
    """Bin starts on the local clock from t0 up to t1; a day across a clock change is 23 or 25 hours."""
    got, t = [], floor(t0, size)
    while t < t1:
        got.append(t)
        t = floor(t + size + min(size / 2, 3600), size)
    return got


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


def chart(events, t0, t1, size, title, unit, labels, bands=(), marks=None, colours=None, order=(), together=False,
          apart=None, points=(), legend=()):
    """One panel a series, all on one scale, as an SVG string.

    events: (time, series, value), times in seconds since the epoch; a bin sums its values.
    bands: (from, to, label) or (from, to, label, colour), shaded across every panel; a colour is 'r,g,b'.
    marks: {series: (time, label)}, a dashed line in that series' panel.
    together: every series in one panel, so they are seen against each other.
    apart: {series: unit}, a series in a panel of its own under the others, on its own scale, its unit said above it.
    points: series drawn as a mark for each event at its own time, as tall as its value; nothing of it is summed.
    legend: what the colours say, under the time labels: (colour, text), or ((from, to), text, low, high) for a
    colour that runs from one to the other.
    Bins follow the local clock: a day's bin starts at local midnight.
    The bin still running at t1 is left out.
    """
    marks, colours, apart = marks or {}, dict(colours or {}), dict(apart or {})
    t1 = floor(t1, size)
    bins = starts(t0, t1, size)
    t0 = bins[0] if bins else t1
    ends = bins[1:] + [t1]
    data = collections.defaultdict(collections.Counter)
    each = collections.defaultdict(list)
    for t, series, value in events:
        if t0 <= t < t1:
            if series in points:
                each[series].append((t, value))
            else:
                data[series][bisect.bisect_right(bins, t) - 1] += value
    seen = set(data) | set(each)
    names = [s for s in order if s in seen] + sorted(s for s in seen if s not in order)
    spare = iter(c for c in BRIGHT if c not in colours.values())
    for s in names:
        if s not in colours:
            colours[s] = next(spare, TEXT)
    highest = lambda group: nice(max([max(data[s].values(), default=0) for s in group if s in data]
                                     + [v for s in group for _, v in each.get(s, ())] + [1]))
    shared = [s for s in names if s not in apart]
    top = highest(shared)
    tall = max(PANEL * 3, 18 * len(shared) + 10) if together else PANEL
    groups = [(g, None, top, tall) for g in ([shared] if together and shared else [[s] for s in shared])]
    groups += [([s], apart[s], highest([s]), PANEL) for s in names if s in apart]
    # 「[Fable 5.2] Bands with nothing under them are still shown: a restart is a restart on a machine nothing else was read of.」
    if not groups and bands and bins:
        groups = [([], None, None, PANEL * 3 if together else PANEL)]
    placed, y = [], TOP
    for group, said, most, high in groups:
        placed.append((group, said, most, high, y))
        y += high + GAP
    bottom = y - GAP if placed else TOP
    # 「[Fable 5.2] The legend's entries in rows: one that would pass the right edge starts the next row.」
    wide = lambda words: 6.4 * len(words)
    room = lambda entry: 20 + wide(entry[1]) if len(entry) == 2 else wide(entry[1]) + 8 + wide(entry[2]) + 4 + 3 * RUN + 4 + wide(entry[3])
    spots, x, row = [], LEFT, 0
    for entry in legend:
        if x > LEFT and x + room(entry) > W - RIGHT:
            x, row = LEFT, row + 1
        spots.append((entry, x, row))
        x += room(entry) + 22
    # 「[Fable 5.2] It stands under the time labels, in the room every drawing has there; rows past that room add their own.」
    H = max(y + BOTTOM, bottom + 42 + LEGEND * row + 12) if legend else y + BOTTOM
    out = [f"<text x='{LEFT}' y='20' font-size='15' font-family='sans-serif' font-weight='bold' fill='{TEXT}'>{escape(title)}</text>"]
    if not bins:
        out.append(f"<text x='{LEFT}' y='36' font-size='12' font-family='sans-serif' fill='{DIM}'>each panel: {escape(unit)}, no bin has finished yet</text>")
        return f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {W} {TOP}' width='{W}' height='{TOP}'>" + ''.join(out) + '</svg>'
    if shared or not names:
        scale = f'0 to {top}' if shared else 'nothing read in this time'
        out.append(f"<text x='{LEFT}' y='36' font-size='12' font-family='sans-serif' fill='{DIM}'>each panel: {escape(unit)}, {scale}</text>")
    X = lambda t: LEFT + (W - LEFT - RIGHT) * (t - t0) / (t1 - t0)
    for band in bands:
        a, b, label = max(band[0], t0), min(band[1], t1), band[2]
        ink = band[3] if len(band) > 3 else BAND
        if a < b:
            out.append(f"<rect x='{X(a):.1f}' y='{TOP}' width='{max(X(b) - X(a), 2):.1f}' height='{bottom - TOP}' fill='rgba({ink},{shade((b - a) / (t1 - t0)):.2f})'/>")
            half = 3.2 * len(label)
            x = min(max((X(a) + X(b)) / 2, LEFT + half), W - RIGHT - half)
            out.append(f"<text x='{x:.1f}' y='{bottom + 32}' font-size='11' font-family='sans-serif' fill='{BANDTEXT}' text-anchor='middle'>{escape(label)}</text>")
    for group, said, most, high, y0 in placed:
        Y = lambda v: y0 + high * (1 - v / (most or 1))
        if said is not None:
            out.append(f"<text x='{LEFT}' y='{y0 - 7}' font-size='11' font-family='sans-serif' fill='{DIM}'>{escape(said)}, 0 to {most}</text>")
        for n, s in enumerate(group):
            out.append(f'''<text x='8' y='{y0 + (high / 2 + 5 if len(group) == 1 else 16 + 18 * n):.1f}' font-size='14' font-family='sans-serif' font-weight='bold' fill='{colours[s]}'>{escape(s)}</text>''')
        for v in (0, most) if most else (0,):
            out.append(f'''<line x1='{LEFT}' x2='{W - RIGHT}' y1='{Y(v):.1f}' y2='{Y(v):.1f}' stroke='{GRID}'/>''')
            out.append(f'''<text x='{LEFT - 6}' y='{Y(v) + 4:.1f}' font-size='11' font-family='monospace' fill='{DIM}' text-anchor='end'>{v}</text>''')
        for n, s in enumerate(group):
            if s in each:
                for t, v in each[s]:
                    out.append(f'''<line x1='{X(t):.1f}' x2='{X(t):.1f}' y1='{Y(0):.1f}' y2='{Y(v):.1f}' stroke='{colours[s]}' stroke-width='2'/>''')
                    out.append(f'''<circle cx='{X(t):.1f}' cy='{Y(v):.1f}' r='3' fill='{colours[s]}'/>''')
            else:
                c = data[s]
                pts = ' '.join(f'{X((a + b) / 2):.1f},{Y(c.get(j, 0)):.1f}' for j, (a, b) in enumerate(zip(bins, ends)))
                out.append(f'''<polyline fill='none' stroke='{colours[s]}' stroke-width='2.2' points='{pts}'/>''')
            if s in marks and t0 <= marks[s][0] <= t1:
                x, ink = X(marks[s][0]), TEXT if len(group) == 1 else colours[s]
                out.append(f'''<line x1='{x:.1f}' x2='{x:.1f}' y1='{y0}' y2='{y0 + high}' stroke='{ink}' stroke-dasharray='4 3'/>''')
                out.append(f'''<text x='{x - 4:.1f}' y='{y0 + 12 + 13 * n}' font-size='11' font-family='sans-serif' fill='{ink}' text-anchor='end'>{escape(marks[s][1])}</text>''')
    for t, label in labels(t0, t1):
        out.append(f"<line x1='{X(t):.1f}' x2='{X(t):.1f}' y1='{bottom}' y2='{bottom + 5}' stroke='{DIM}'/>")
        out.append(f"<text x='{X(t):.1f}' y='{bottom + 18}' font-size='11' font-family='sans-serif' fill='{DIM}' text-anchor='middle'>{escape(label)}</text>")
    for entry, x, row in spots:
        y = bottom + 42 + LEGEND * row
        say = lambda x, words: out.append(f"<text x='{x:.1f}' y='{y}' font-size='11' font-family='sans-serif' fill='{DIM}'>{escape(words)}</text>")
        if len(entry) == 2:
            out.append(f"<rect x='{x:.1f}' y='{y - 9}' width='14' height='9' fill='rgb({entry[0]})'/>")
            say(x + 20, entry[1])
        else:
            (lo, hi), words, low, high = entry
            say(x, words)
            x += wide(words) + 8
            say(x, low)
            x += wide(low) + 4
            lo, hi = [[int(v) for v in c.split(',')] for c in (lo, hi)]
            for k in range(RUN):
                ink = ','.join(str(round(a + (b - a) * k / (RUN - 1))) for a, b in zip(lo, hi))
                out.append(f"<rect x='{x + 3 * k:.1f}' y='{y - 9}' width='3' height='9' fill='rgb({ink})'/>")
            say(x + 3 * RUN + 4, high)
    return f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {W} {H}' width='{W}' height='{H}'>" + ''.join(out) + '</svg>'


def run(low, high, value, colours):
    """The colour of `value` on a run from colours[0] at `low` to colours[1] at `high`, as 'r,g,b'."""
    part = 0 if high <= low else min(1, max(0, (value - low) / (high - low)))
    lo, hi = [[int(v) for v in c.split(',')] for c in colours]
    return ','.join(str(round(a + (b - a) * part)) for a, b in zip(lo, hi))


def png(svg, fonts, background='#171717', scale=2):
    """chart()'s drawing as PNG bytes, for where an SVG is not shown: a mail.

    fonts: the TrueType files it writes with, as {'sans': path, 'bold': path, 'mono': path}.
    background: painted under it; a picture has no page of its own to show through.
    Needs Pillow.
    """
    import io
    from xml.etree import ElementTree
    from PIL import Image, ImageDraw, ImageFont

    def ink(c):
        if c.startswith('#'):
            return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) + (255,)
        parts = c[c.index('(') + 1:c.rindex(')')].split(',')
        return tuple(int(float(v)) for v in parts[:3]) + (round(float(parts[3]) * 255) if len(parts) > 3 else 255,)

    root = ElementTree.fromstring(svg)
    k = scale * 2      # drawn at twice the size it is handed back at, so lines come out smooth
    img = Image.new('RGB', (round(float(root.get('width')) * k), round(float(root.get('height')) * k)), ink(background)[:3])
    draw = ImageDraw.Draw(img, 'RGBA')
    faces = {}

    def face(el):
        which = 'mono' if el.get('font-family') == 'monospace' else 'bold' if el.get('font-weight') == 'bold' else 'sans'
        key = (which, el.get('font-size'))
        if key not in faces:
            faces[key] = ImageFont.truetype(fonts[which], round(float(el.get('font-size')) * k))
        return faces[key]

    f = lambda el, name, default='0': float(el.get(name, default)) * k
    for el in root:
        tag = el.tag.rsplit('}', 1)[-1]
        if tag == 'text':
            anchor = {'middle': 'ms', 'end': 'rs'}.get(el.get('text-anchor'), 'ls')
            draw.text((f(el, 'x'), f(el, 'y')), el.text or '', font=face(el), fill=ink(el.get('fill')), anchor=anchor)
        elif tag == 'rect':
            if f(el, 'width') >= 1 and f(el, 'height') >= 1:
                draw.rectangle([f(el, 'x'), f(el, 'y'), f(el, 'x') + f(el, 'width') - 1, f(el, 'y') + f(el, 'height') - 1], fill=ink(el.get('fill')))
        elif tag == 'line':
            x1, y1, x2, y2 = f(el, 'x1'), f(el, 'y1'), f(el, 'x2'), f(el, 'y2')
            wide = max(1, round(f(el, 'stroke-width', '1')))
            if el.get('stroke-dasharray'):
                on, off = [float(v) * k for v in el.get('stroke-dasharray').split()]
                length = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
                at = 0
                while at < length:
                    a, b = at / length, min(at + on, length) / length
                    draw.line([x1 + (x2 - x1) * a, y1 + (y2 - y1) * a, x1 + (x2 - x1) * b, y1 + (y2 - y1) * b], fill=ink(el.get('stroke')), width=wide)
                    at += on + off
            else:
                draw.line([x1, y1, x2, y2], fill=ink(el.get('stroke')), width=wide)
        elif tag == 'polyline':
            pts = [tuple(float(v) * k for v in p.split(',')) for p in el.get('points').split()]
            if len(pts) > 1:
                draw.line(pts, fill=ink(el.get('stroke')), width=max(1, round(f(el, 'stroke-width', '1'))), joint='curve')
        elif tag == 'circle':
            r = f(el, 'r')
            draw.ellipse([f(el, 'cx') - r, f(el, 'cy') - r, f(el, 'cx') + r, f(el, 'cy') + r], fill=ink(el.get('fill')))
        else:
            raise ValueError(f'chronograph.png cannot paint <{tag}>: chart() draws text, rect, line, polyline and circle')
    out = io.BytesIO()
    img.resize((img.width // 2, img.height // 2), Image.LANCZOS).save(out, 'PNG', optimize=True)
    return out.getvalue()


def panels(*args, **kwargs):
    """chart(), shown in the notebook."""
    from IPython.display import SVG, display
    display(SVG(chart(*args, **kwargs)))
