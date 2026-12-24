"""The handler's route, called as pyre calls it: python3 draws.py <handlers/chart.py>

pyre hands a @route function its request with the body as bytes and takes back
status, headers and body. `route` is pyre's; here it is the decorator that
changes nothing.
"""
import json
import struct
import sys

source = open(sys.argv[1]).read()
scope = {'route': lambda method, path: (lambda fn: fn)}
exec(compile(source, sys.argv[1], 'exec'), scope)
png = scope['png']

T0 = 1796947200
asked = {
    'events': [[T0 + h * 10800 + 60, s, 40 + h] for h in range(56) for s in ('CPU', 'memory')] + [[T0 + 90000, 'query', 77]],
    't0': T0, 't1': T0 + 7 * 86400, 'size': 10800, 'title': 'A week', 'unit': 'percent',
    'labels': {'every': 24, 'as': '%a %d'},
    'bands': [[T0 + 3600, T0 + 3601, '', 85.4], [T0 + 7200, T0 + 7201, '', 2], [T0 + 200000, T0 + 260000, '', '239,68,68']],
    'run': {'low': 2, 'high': 85.4, 'colours': ['250,204,21', '168,85,247']}, 'tz': 'UTC',
    'together': True, 'apart': {'query': 'milliseconds'}, 'points': ['query'],
    'legend': [[['250,204,21', '168,85,247'], 'restart, by how long the boot took', '2 s', '85 s'], ['239,68,68', 'downtime']],
    'width': 600, 'left': 78, 'background': '#242427',
}
import os
ZONE_BEFORE = os.environ.get('TZ')
answer = png({'method': 'POST', 'path': '/png', 'query': '', 'headers': {}, 'body': json.dumps(asked).encode()})
assert answer['status'] == 200, answer
assert answer['headers']['Content-Type'] == 'image/png', answer['headers']
body = answer['body']
assert body[:8] == b'\x89PNG\r\n\x1a\n', body[:16]
width, height = struct.unpack('>II', body[16:24])
assert width == 1200, width
print(f'a chart was drawn: {width} by {height}, {len(body)} bytes')

# 「[Fable 5.2] A band whose colour is a number is coloured on the run, and the picture holds both ends of it.」
import io
from PIL import Image
seen = [colour for _, colour in Image.open(io.BytesIO(body)).convert('RGB').getcolors(maxcolors=1 << 24)]
near = lambda want: any(all(abs(a - b) <= 40 for a, b in zip(px, want)) for px in seen)
assert near((168, 85, 247)), 'no purple: the longest boot is not on the run'
assert near((250, 204, 21)), 'no yellow: the shortest boot is not on the run'
print('a restart is coloured by how long its boot took')

assert os.environ.get('TZ') == ZONE_BEFORE, 'the time zone asked for one chart stayed set'
print('the time zone asked for one chart is not kept')

norun = dict(asked)
del norun['run']
unrun = png({'method': 'POST', 'path': '/png', 'query': '', 'headers': {}, 'body': json.dumps(norun).encode()})
assert unrun['status'] == 400 and 'no run' in unrun['body'], unrun
print('a band coloured by a number with no run is refused:', json.loads(unrun['body'])['error'])

print('every check held')
