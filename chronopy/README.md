# chronopy

[pyre](https://github.com/teranos/pyre) with chronograph inside it, so a QNTX node can draw a chart as a picture: a mail shows no SVG.

It serves, below `/api/chronopy` on the node:

| | |
|---|---|
| `POST /png` | One chart as a PNG. The body is `chronograph.chart`'s arguments by name, as JSON. |

Beside `chart`'s own arguments the body takes:

| Key | |
|---|---|
| `labels` | `{"every": hours, "as": format}`, what `chronograph.every` takes. |
| `width`, `left` | The drawing's width and where its panels begin, when not chronograph's own. |
| `background`, `scale` | What `chronograph.png` takes. |

A body that is not JSON, or a chart missing an argument, is a 400 that says which.

## Putting it on a node

As otaripy is put on one ([its README](https://github.com/teranos/otari-qntx/tree/otaripy-is-otari-inside-pyre/otaripy#putting-it-on-a-node)): the record by this folder's tree URL, the config, enable, and the build arrives as the artifact of a successful run of [the workflow](../.github/workflows/chronopy.yml) on the branch the URL names.

```json
{"config": {"site_dir": "/var/lib/qntx/chronopy-site"}}
```

The record names no namespace: the plugin stands in none and reads its handler from its build.

## What the build carries

The interpreter, Pillow, `chronograph.py` as this repository holds it, and the three DejaVu faces `png()` writes with. [`ci/package.sh`](ci/package.sh) makes it a tree that runs without `/nix`, and the workflow runs [`tests/draws.py`](tests/draws.py) on that tree on the box's own Debian.
