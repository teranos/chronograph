#!/usr/bin/env bash
# 「[Fable 5.2] Fail when any ELF in a tree asks for a GLIBC symbol version above the」
# 「[Fable 5.2] target's C library, naming the file and the version it asks for.」
#
# 「[Fable 5.2] usage: glibc.sh <tree> <target glibc, e.g. 2.41> [readelf]」
#
# 「[Fable 5.2] The tree carries no C library of its own (package.sh leaves libc, libm, the」
# 「[Fable 5.2] loader and the rest to the target), so every ELF in it runs on the target's.」
# 「[Fable 5.2] From otaripy's (teranos/otari-qntx otaripy/ci/glibc.sh at 9615d21).」

set -euo pipefail

TREE=${1:?usage: glibc.sh <tree> <target glibc> [readelf]}
TARGET=${2:?usage: glibc.sh <tree> <target glibc> [readelf]}
READELF=${3:-readelf}

# 「[Fable 5.2] Whether version $1 is above $2, both as N.N.」
above() {
    [ "$1" != "$2" ] && [ "$(printf '%s\n%s\n' "$1" "$2" | sort -V | tail -n 1)" = "$1" ]
}

# 「[Fable 5.2] Every word of readelf's version sections that begins GLIBC_, without it.」
glibc_words() {
    awk '{
        for (i = 1; i <= NF; i++)
            if (index($i, "GLIBC_") == 1 && index($i, "GLIBC_PRIVATE") != 1)
                print substr($i, 7)
    }'
}

checked=0
too_new=0
while IFS= read -r -d '' file; do
    [ "$(head -c 4 "$file" | tail -c 3)" = "ELF" ] || continue
    checked=$((checked + 1))
    if ! versions=$("$READELF" -V --wide "$file" 2>&1); then
        echo "${file#"$TREE"/} could not be read: $versions" >&2
        too_new=$((too_new + 1))
        continue
    fi
    asked=$(printf '%s\n' "$versions" | glibc_words | sort -uV | tail -n 1)
    [ -n "$asked" ] || continue
    if above "$asked" "$TARGET"; then
        echo "${file#"$TREE"/} asks for GLIBC_$asked, above the target's $TARGET" >&2
        too_new=$((too_new + 1))
    fi
done < <(find "$TREE" -type f -print0)

echo "glibc: $checked ELF files read, $too_new unreadable or asking for more than GLIBC_$TARGET"
[ "$too_new" -eq 0 ]
