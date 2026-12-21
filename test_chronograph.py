import datetime as dt
import unittest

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


if __name__ == '__main__':
    unittest.main()
