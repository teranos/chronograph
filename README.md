# chronograph

"its really important information presented to me is readable"

"i actually liked the black dark first bright lines high contrast style"

"because its just about a specific instrument to show things over a timescale in a specific way to me."

```python
import sys
sys.path.insert(0, '/path/to/chronograph')
import chronograph

chronograph.panels(events, t0, t1, 3600, 'Writes per hour', 'writes per hour',
                   chronograph.every(12, '%d %b %H:%M'), bands=bands, marks=marks)
```

`events` are `(time, series, value)`. The arguments are in `chronograph.chart`'s docstring.

「[Fable 5.2] Where an SVG is not shown, such as a mail, `chronograph.png(svg, fonts)` paints the same drawing as a PNG with Pillow; `fonts` names the TrueType files it writes with.」
