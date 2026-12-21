"""Three bands of three hours, ten minutes and a minute, on twelve hours: python examples/short_bands.py > short-bands.svg"""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import chronograph

t0 = dt.datetime(2026, 12, 21, 0, 0).timestamp()
events = [(t0 + m * 60, s, 1) for m in range(0, 12 * 60, 3) for s in ('a', 'b')]
print(chronograph.chart(events, t0, t0 + 12 * 3600, 600, 'Short bands', 'per 10 minutes', chronograph.every(2, '%H:%M'),
                        bands=[(t0 + 2 * 3600, t0 + 5 * 3600, 'three hours'),
                               (t0 + 7 * 3600, t0 + 7 * 3600 + 600, 'ten minutes'),
                               (t0 + 10 * 3600, t0 + 10 * 3600 + 60, 'a minute')]))
