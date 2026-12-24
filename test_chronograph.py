import datetime as dt
import os
import time
import unittest
from xml.dom import minidom

import chronograph

HOUR = 3600
T0 = dt.datetime(2026, 12, 21, 0, 0).timestamp()


def draw(**kw):
    events = [(T0 + h * HOUR + 60, s, 1) for h in range(6) for s in ('a', 'b')]
    args = dict(events=events, t0=T0, t1=T0 + 6 * HOUR + 1800, size=HOUR, title='title', unit='per hour',
                labels=chronograph.every(2, '%H:%M'))
    args.update(kw)
    return chronograph.chart(**args)


class Chart(unittest.TestCase):
    def test_paints_no_background(self):
        svg = draw()
        self.assertNotIn('<rect', svg)
        self.assertNotIn('white', svg)

    def test_one_panel_a_series(self):
        svg = draw()
        self.assertEqual(svg.count('<polyline'), 2)

    def test_the_bin_still_running_is_left_out(self):
        svg = draw()
        points = svg.split("points='")[1].split("'")[0].split()
        self.assertEqual(len(points), 6)

    def test_says_its_unit_and_scale(self):
        self.assertIn('each panel: per hour, 0 to 10', draw())

    def test_a_band_is_shaded_and_named(self):
        svg = draw(bands=[(T0 + HOUR, T0 + 2 * HOUR, 'down')])
        self.assertIn('<rect', svg)
        self.assertIn('>down</text>', svg)

    def test_a_mark_is_drawn_in_its_panel(self):
        svg = draw(marks={'b': (T0 + 3 * HOUR, 'from 03:00')})
        self.assertIn('stroke-dasharray', svg)
        self.assertIn('>from 03:00</text>', svg)

    def test_series_follow_the_order_given(self):
        svg = draw(order=['b', 'a'])
        self.assertLess(svg.index('>b</text>'), svg.index('>a</text>'))

    def test_labels_fall_within_the_window(self):
        labels = chronograph.every(2, '%H:%M')(T0 + 1800, T0 + 5 * HOUR)
        self.assertEqual([l for _, l in labels], ['02:00', '04:00'])

    def test_together_is_one_panel_with_every_series(self):
        svg = draw(together=True)
        self.assertEqual(svg.count('<polyline'), 2)
        self.assertEqual(svg.count('stroke-dasharray'), 0)
        apart = draw()
        self.assertEqual(svg.count(chronograph.GRID), apart.count(chronograph.GRID) // 2)

    def test_together_marks_each_series_in_its_colour(self):
        svg = draw(together=True, marks={'a': (T0 + 2 * HOUR, 'a changed'), 'b': (T0 + 3 * HOUR, 'b changed')},
                   colours={'a': '#111111', 'b': '#222222'})
        self.assertIn('a changed', svg)
        self.assertIn('b changed', svg)
        self.assertEqual(svg.count('stroke-dasharray'), 2)

    def test_text_is_escaped(self):
        svg = draw(title='R&D <now>', bands=[(T0 + HOUR, T0 + 2 * HOUR, 'Q & K')], marks={'a': (T0 + HOUR, '<from>')})
        minidom.parseString(svg)
        self.assertIn('R&amp;D &lt;now&gt;', svg)

    def test_a_window_with_no_finished_bin_says_so(self):
        svg = draw(t0=T0 + 60, t1=T0 + 1800)
        minidom.parseString(svg)
        self.assertIn('no bin has finished yet', svg)
        self.assertNotIn('<polyline', svg)

    def test_a_short_band_is_brighter(self):
        def fill(a, b):
            return draw(bands=[(a, b, 'x')]).split("<rect")[1].split("fill='")[1].split("'")[0]
        long, short, shortest = fill(T0, T0 + 3 * HOUR), fill(T0 + HOUR, T0 + HOUR + 600), fill(T0 + HOUR, T0 + HOUR + 10)
        self.assertEqual(long, 'rgba(251,191,36,0.13)')
        alpha = lambda f: float(f.rsplit(',', 1)[1].rstrip(')'))
        self.assertLess(alpha(long), alpha(short))
        self.assertLess(alpha(short), alpha(shortest))
        self.assertEqual(alpha(shortest), chronograph.BRIGHTEST)

    def test_a_band_with_no_panels_has_no_negative_height(self):
        svg = draw(events=[], bands=[(T0 + HOUR, T0 + 2 * HOUR, 'down')])
        self.assertNotIn("height='-", svg)


    def test_a_band_takes_the_colour_it_is_given(self):
        svg = draw(bands=[(T0 + HOUR, T0 + HOUR + 10, '', '168,85,247'), (T0 + 2 * HOUR, T0 + 2 * HOUR + 10, '')])
        self.assertIn("fill='rgba(168,85,247,", svg)
        self.assertIn("fill='rgba(251,191,36,", svg)

    def test_a_colour_runs_from_one_to_the_other(self):
        ends = ('250,204,21', '168,85,247')
        self.assertEqual(chronograph.run(2, 85, 2, ends), ends[0])
        self.assertEqual(chronograph.run(2, 85, 85, ends), ends[1])
        self.assertEqual(chronograph.run(2, 85, 500, ends), ends[1])
        self.assertEqual(chronograph.run(5, 5, 5, ends), ends[0])

    def test_a_series_apart_has_its_own_panel_scale_and_unit(self):
        events = [(T0 + h * HOUR + 60, 'a', 400) for h in range(6)] + [(T0 + h * HOUR + 60, 'slow', 7) for h in range(6)]
        svg = draw(events=events, apart={'slow': 'milliseconds'})
        self.assertIn('each panel: per hour, 0 to 400', svg)
        self.assertIn('>milliseconds, 0 to 10</text>', svg)
        self.assertEqual(svg.count('<polyline'), 2)

    def test_points_are_a_mark_each_and_nothing_of_them_is_summed(self):
        events = [(T0 + HOUR + n, 'query', 8) for n in range(5)]
        svg = draw(events=events, points=('query',))
        self.assertEqual(svg.count('<circle'), 5)
        self.assertNotIn('<polyline', svg)
        self.assertIn('0 to 10', svg)

    def test_a_legend_says_what_the_colours_say(self):
        svg = draw(legend=[(('250,204,21', '168,85,247'), 'restart, by boot time', '2 s', '85 s'), ('239,68,68', 'downtime')])
        minidom.parseString(svg)
        for words in ('restart, by boot time', '2 s', '85 s', 'downtime'):
            self.assertIn(f'>{words}</text>', svg)
        self.assertIn("fill='rgb(250,204,21)'", svg)
        self.assertIn("fill='rgb(168,85,247)'", svg)
        self.assertIn("fill='rgb(239,68,68)'", svg)
        # 「[Fable 5.2] It stands under the time labels, in the room a drawing has there.」
        height = lambda s: int(s.split("height='")[1].split("'")[0])
        self.assertEqual(height(svg), height(draw()))

    def test_a_legend_longer_than_the_drawing_is_wide_goes_on_in_rows(self):
        entries = [('239,68,68', 'downtime: half an hour with no reading')] * 6
        svg = draw(legend=entries)
        minidom.parseString(svg)
        texts = [t for t in svg.split('<text ')[1:] if '>downtime: half an hour with no reading</text>' in t]
        self.assertEqual(len(texts), 6)
        at = lambda t, key: float(t.split(f"{key}='")[1].split("'")[0])
        rows = sorted({at(t, 'y') for t in texts})
        self.assertGreater(len(rows), 1)
        self.assertEqual([b - a for a, b in zip(rows, rows[1:])], [chronograph.LEGEND] * (len(rows) - 1))
        for t in texts:
            self.assertLess(at(t, 'x') + 6.4 * len('downtime: half an hour with no reading'), chronograph.W - chronograph.RIGHT)
        height = lambda s: int(s.split("height='")[1].split("'")[0])
        self.assertGreaterEqual(height(svg), rows[-1] + 12)
        self.assertGreater(height(draw(legend=entries * 3)), height(draw()))

    def test_bands_with_nothing_read_under_them_are_still_shown(self):
        svg = draw(events=[], bands=[(T0 + HOUR, T0 + HOUR + 10, '')])
        self.assertIn('each panel: per hour, nothing read in this time', svg)
        self.assertIn("height='62'", svg)
        self.assertNotIn('<polyline', svg)


def fonts():
    """The DejaVu files png() is handed here: $CHRONOGRAPH_FONTS, or where Ubuntu keeps them."""
    for folder in (os.environ.get('CHRONOGRAPH_FONTS'), '/usr/share/fonts/truetype/dejavu'):
        if folder and os.path.exists(os.path.join(folder, 'DejaVuSans.ttf')):
            return {k: os.path.join(folder, f) for k, f in (('sans', 'DejaVuSans.ttf'), ('bold', 'DejaVuSans-Bold.ttf'), ('mono', 'DejaVuSansMono.ttf'))}
    return None


def pillow():
    try:
        import PIL
        return True
    except ImportError:
        return False


@unittest.skipUnless(pillow() and fonts(), 'png() needs Pillow and the DejaVu fonts: pip install pillow, CHRONOGRAPH_FONTS=<folder>')
class Png(unittest.TestCase):
    def test_a_chart_is_painted_as_a_png_twice_its_size(self):
        import io
        from PIL import Image
        svg = draw(together=True, bands=[(T0 + HOUR, T0 + HOUR + 10, '', '168,85,247')], marks={'a': (T0 + 2 * HOUR, 'changed')},
                   events=[(T0 + h * HOUR + 60, 'a', 1) for h in range(6)] + [(T0 + HOUR, 'q', 5)], points=('q',), apart={'q': 'ms'},
                   legend=[('239,68,68', 'downtime')])
        data = chronograph.png(svg, fonts(), background='#242427')
        self.assertEqual(data[:8], b'\x89PNG\r\n\x1a\n')
        img = Image.open(io.BytesIO(data))
        height = int(svg.split("height='")[1].split("'")[0])
        self.assertEqual(img.size, (chronograph.W * 2, height * 2))
        self.assertEqual(img.getpixel((2, 2)), (0x24, 0x24, 0x27))
        self.assertGreater(len(set(img.getdata())), 20)

    def test_what_it_cannot_paint_is_said(self):
        with self.assertRaises(ValueError) as said:
            chronograph.png("<svg xmlns='http://www.w3.org/2000/svg' width='10' height='10'><path d='M0 0'/></svg>", fonts())
        self.assertIn('<path>', str(said.exception))


class LocalClock(unittest.TestCase):
    def setUp(self):
        self.tz = os.environ.get('TZ')

    def tearDown(self):
        if self.tz is None:
            os.environ.pop('TZ', None)
        else:
            os.environ['TZ'] = self.tz
        time.tzset()

    def zone(self, name):
        os.environ['TZ'] = name
        time.tzset()

    def test_a_day_starts_at_local_midnight(self):
        for name in ('UTC', 'Europe/Amsterdam', 'Asia/Kolkata', 'America/St_Johns'):
            self.zone(name)
            t0 = dt.datetime(2026, 12, 20, 15, 0).timestamp()
            got = [dt.datetime.fromtimestamp(t) for t in chronograph.starts(t0, t0 + 3 * 86400, 86400)]
            self.assertEqual([(d.day, d.hour, d.minute) for d in got], [(20, 0, 0), (21, 0, 0), (22, 0, 0), (23, 0, 0)], name)

    def test_a_day_across_a_clock_change_is_its_own_length(self):
        self.zone('Europe/Amsterdam')
        got = chronograph.starts(dt.datetime(2026, 10, 24).timestamp(), dt.datetime(2026, 10, 28).timestamp(), 86400)
        self.assertEqual([round((b - a) / HOUR) for a, b in zip(got, got[1:])], [24, 25, 24])
        got = chronograph.starts(dt.datetime(2026, 3, 28).timestamp(), dt.datetime(2026, 4, 1).timestamp(), 86400)
        self.assertEqual([round((b - a) / HOUR) for a, b in zip(got, got[1:])], [24, 23, 24])

    def test_an_hour_starts_on_the_local_hour(self):
        self.zone('Asia/Kolkata')
        t0 = dt.datetime(2026, 12, 21, 0, 0).timestamp()
        got = [dt.datetime.fromtimestamp(t) for t in chronograph.starts(t0 + 60, t0 + 3 * HOUR, HOUR)]
        self.assertEqual([(d.hour, d.minute) for d in got], [(0, 0), (1, 0), (2, 0)])


if __name__ == '__main__':
    unittest.main()
