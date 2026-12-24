# 「[Fable 5.2] chronopy」

「[Fable 5.2] [pyre](https://github.com/teranos/pyre) with chronograph inside it, so a QNTX node can draw a chart as a picture: a mail shows no SVG.」

「[Fable 5.2] It serves, below `/api/chronopy` on the node:」

| | |
|---|---|
| `POST /png` | One chart as a PNG. The body is `chronograph.chart`'s arguments by name, as JSON. |

「[Fable 5.2] Beside `chart`'s own arguments the body takes:」

| Key | |
|---|---|
| `labels` | `{"every": hours, "as": format}`, what `chronograph.every` takes. |
| `width`, `left` | The drawing's width and where its panels begin, when not chronograph's own. |
| `background`, `scale` | What `chronograph.png` takes. |

「[Fable 5.2] A body that is not JSON, or a chart missing an argument, is a 400 that says which.」

## 「[Fable 5.2] Putting it on a node」

「[Fable 5.2] As otaripy is put on one ([its README](https://github.com/teranos/otari-qntx/tree/otaripy-is-otari-inside-pyre/otaripy#putting-it-on-a-node)): the record by this folder's tree URL, the config, enable, and the build arrives as the artifact of a successful run of [the workflow](../.github/workflows/chronopy.yml) on the branch the URL names.」

```json
「[Fable 5.2] {"config": {"site_dir": "/var/lib/qntx/chronopy-site"}}」
```

「[Fable 5.2] The record names no namespace: the plugin stands in none and reads its handler from its build.」

## 「[Fable 5.2] What the build carries」

「[Fable 5.2] The interpreter, Pillow, `chronograph.py` as this repository holds it, and the three DejaVu faces `png()` writes with. [`ci/package.sh`](ci/package.sh) makes it a tree that runs without `/nix`, and the workflow runs [`tests/draws.py`](tests/draws.py) on that tree on the box's own Debian.」
