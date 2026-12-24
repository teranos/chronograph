#!/usr/bin/env bash
# 「[Fable 5.2] Fail when the archive is larger than the node can take, and say what in the」
# 「[Fable 5.2] tree is largest.」
#
# 「[Fable 5.2] usage: size.sh <archive> <tree> <max bytes>」
#
# 「[Fable 5.2] The node downloads a plugin's artifact within its GitHub client's 30 s and」
# 「[Fable 5.2] holds it whole in memory to unzip it (QNTX server/plugin_artifacts.go).」
# 「[Fable 5.2] From otaripy's (teranos/otari-qntx otaripy/ci/size.sh at 9615d21), which」
# 「[Fable 5.2] measured about 6.9 MB/s on q and holds itself under 150,000,000 bytes.」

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
