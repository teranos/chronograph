#!/usr/bin/env bash
# Fail when the archive is larger than the node can take, and say what in the
# tree is largest.
#
# usage: size.sh <archive> <tree> <max bytes>
#
# The node downloads a plugin's artifact within its GitHub client's 30 s and
# holds it whole in memory to unzip it (QNTX server/plugin_artifacts.go).
# From otaripy's (teranos/otari-qntx otaripy/ci/size.sh at 9615d21), which
# measured about 6.9 MB/s on q and holds itself under 150,000,000 bytes.

set -euo pipefail

ARCHIVE=${1:?usage: size.sh <archive> <tree> <max bytes>}
TREE=${2:?usage: size.sh <archive> <tree> <max bytes>}
MAX=${3:?usage: size.sh <archive> <tree> <max bytes>}

size=$(wc -c < "$ARCHIVE" | tr -d ' ')
echo "archive: $size bytes, bound $MAX"
echo "tree, largest parts:"
du -sk "$TREE"/* "$TREE"/python/* "$TREE"/python/lib/python3.13/site-packages/* 2>/dev/null \
    | sort -rn | awk 'NR <= 20 {printf "  %8.1f MB  %s\n", $1 / 1024, $2}'
if [ "$size" -gt "$MAX" ]; then
    echo "the archive is $size bytes, over the $MAX the node takes" >&2
    exit 1
fi
