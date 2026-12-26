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
