# 「[Fable 5.2] The handler chronopy serves, carried by the build beside the plugin's」
# 「[Fable 5.2] binary. pyre reads @route off it at Initialize.」
import json
import os
import time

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
    run: {"low", "high", "colours": [from, to]}: a band whose colour is a number is coloured as
    chronograph.run colours that number.
    tz: the time zone the bins and time labels follow, when not the machine's own.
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
    numbered = [band for band in named.get('bands', ()) if len(band) > 3 and isinstance(band[3], (int, float))]
    if numbered and 'run' not in asked:
        return said(400, f'{len(numbered)} bands are coloured by a number and the chart names no run to colour them on')
    if 'run' in asked and 'bands' in named:
        try:
            low, high, colours = asked['run']['low'], asked['run']['high'], asked['run']['colours']
        except (KeyError, TypeError) as e:
            return said(400, f'run is missing {e}: low, high and colours are needed')
        named['bands'] = [
            band[:3] + [chronograph.run(low, high, band[3], colours)] if len(band) > 3 and isinstance(band[3], (int, float)) else band
            for band in named['bands']
        ]
    own = chronograph.W, chronograph.LEFT, os.environ.get('TZ')
    chronograph.W, chronograph.LEFT = asked.get('width', own[0]), asked.get('left', own[1])
    if 'tz' in asked:
        os.environ['TZ'] = asked['tz']
        time.tzset()
    try:
        svg = chronograph.chart(*args, **named)
    finally:
        chronograph.W, chronograph.LEFT = own[:2]
        if 'tz' in asked:
            if own[2] is None:
                del os.environ['TZ']
            else:
                os.environ['TZ'] = own[2]
            time.tzset()
    fonts = {face: os.path.join(FONTS, name) for face, name in FACES.items()}
    picture = chronograph.png(svg, fonts, background=asked.get('background', '#171717'), scale=asked.get('scale', 2))
    return {'status': 200, 'headers': {'Content-Type': 'image/png'}, 'body': picture}
