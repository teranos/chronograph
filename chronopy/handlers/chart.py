# 「[Fable 5.2] The handler chronopy serves, carried by the build beside the plugin's」
# 「[Fable 5.2] binary. pyre reads @route off it at Initialize.」
import json
import os

import chronograph

FONTS = os.path.join(os.path.dirname(chronograph.__file__), 'chronograph_fonts')
FACES = {'sans': 'DejaVuSans.ttf', 'bold': 'DejaVuSans-Bold.ttf', 'mono': 'DejaVuSansMono.ttf'}


def said(status, why):
    return {'status': status, 'headers': {'Content-Type': 'application/json'}, 'body': json.dumps({'error': why})}


@route('POST', '/png')
def png(request):
    """One chart as a PNG.

    The body is chart()'s arguments by name, as JSON, with these apart:
    labels: {"every": hours, "as": strftime format}, what chronograph.every takes.
    width, left: the drawing's width and where its panels begin, when not chronograph's own.
    background, scale: what png() takes.
    """
    try:
        asked = json.loads(request['body'])
    except ValueError as e:
        return said(400, f'the body is not JSON: {e}')
    try:
        labels = chronograph.every(asked['labels']['every'], asked['labels']['as'])
        args = [asked['events'], asked['t0'], asked['t1'], asked['size'], asked['title'], asked['unit'], labels]
    except (KeyError, TypeError) as e:
        return said(400, f'the chart is missing {e}: events, t0, t1, size, title, unit and labels are needed')
    named = {k: asked[k] for k in ('bands', 'marks', 'colours', 'order', 'together', 'apart', 'points', 'legend') if k in asked}
    if 'legend' in named:
        named['legend'] = [tuple(tuple(part) if isinstance(part, list) else part for part in entry) for entry in named['legend']]
    own = chronograph.W, chronograph.LEFT
    chronograph.W, chronograph.LEFT = asked.get('width', own[0]), asked.get('left', own[1])
    try:
        svg = chronograph.chart(*args, **named)
    finally:
        chronograph.W, chronograph.LEFT = own
    fonts = {face: os.path.join(FONTS, name) for face, name in FACES.items()}
    picture = chronograph.png(svg, fonts, background=asked.get('background', '#171717'), scale=asked.get('scale', 2))
    return {'status': 200, 'headers': {'Content-Type': 'image/png'}, 'body': picture}
