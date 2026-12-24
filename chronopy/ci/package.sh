#!/usr/bin/env bash
# 「[Fable 5.2] Package the Nix-built chronopy as a tree that runs off the Nix store.」
#
# 「[Fable 5.2] From otaripy's (teranos/otari-qntx otaripy/ci/package.sh at 9615d21), which」
# 「[Fable 5.2] is capy's, with the names made chronopy's. What differs: the Python env is」
# 「[Fable 5.2] handed in, as `nix build .#python` prints it, and not read out of nix's」
# 「[Fable 5.2] wrapper; and bin/python3 is the interpreter's own (the flake joins python313」
# 「[Fable 5.2] first), so no launcher is unwrapped.」
#
# 「[Fable 5.2] usage: package.sh <nix-result-dir> <python-env-dir> <output-dir>」

set -euo pipefail

OUTBIN=${1:?usage: package.sh <nix-result-dir> <python-env-dir> <output-dir>}
PYENV=${2:?usage: package.sh <nix-result-dir> <python-env-dir> <output-dir>}
OUT=${3:?usage: package.sh <nix-result-dir> <python-env-dir> <output-dir>}

# 「[Fable 5.2] Where the loader lives on every mainstream x86-64 Linux, the box included.」
INTERP=/lib64/ld-linux-x86-64.so.2

# 「[Fable 5.2] The real ELF sits behind nix's wrapper, which hardcodes store paths.」
BINARY="$OUTBIN/bin/.qntx-chronopy-plugin-wrapped"
[ -f "$BINARY" ] || BINARY="$OUTBIN/bin/qntx-chronopy-plugin"

is_elf() {
    [ "$(head -c 4 "$1" | tail -c 3)" = "ELF" ]
}

# 「[Fable 5.2] Inseparable from the interpreter above, so left to the target's glibc.」
is_system_library() {
    case "$1" in
        libc.so.6 | libm.so.6 | libdl.so.2 | librt.so.1 | libutil.so.1) return 0 ;;
        libpthread.so.0 | libresolv.so.2 | libanl.so.1) return 0 ;;
        ld-linux-x86-64.so.2) return 0 ;;
        *) return 1 ;;
    esac
}

mkdir -p "$OUT/lib"
install -m 0755 "$BINARY" "$OUT/qntx-chronopy-plugin.bin"

copy_store_libs() {
    local target=$1 copied=0
    while read -r soname arrow path _; do
        [ "$arrow" = "=>" ] || continue
        case "$path" in /nix/store/*) ;; *) continue ;; esac
        # 「[Fable 5.2] A library a wheel bundles is in the tree already, beside the」
        # 「[Fable 5.2] extension that loads it by its own $ORIGIN, which the patch below keeps.」
        case "$path" in */site-packages/*) continue ;; esac
        is_system_library "$soname" && continue
        [ -f "$OUT/lib/$soname" ] && continue
        cp -L "$path" "$OUT/lib/$soname"
        chmod 0644 "$OUT/lib/$soname"
        strip --strip-unneeded "$OUT/lib/$soname"
        copied=$((copied + 1))
    done < <(ldd "$target" 2>/dev/null || true)
    echo "$copied"
}

n=$(copy_store_libs "$OUT/qntx-chronopy-plugin.bin")
if [ "$n" -eq 0 ]; then
    echo "no store libraries found in ldd output: nothing was packaged" >&2
    exit 1
fi
echo "binary: copied $n libraries"

[ -x "$PYENV/bin/python3" ] || { echo "no interpreter at $PYENV/bin/python3" >&2; exit 1; }
echo "python env: $PYENV"

# 「[Fable 5.2] Dereferenced: a nix env is a forest of symlinks into paths the target lacks.」
mkdir -p "$OUT/python"
cp -RL "$PYENV"/. "$OUT/python/"
chmod -R u+w "$OUT/python"

# 「[Fable 5.2] What the plugin never loads, out of the tree before anything is patched.」
du -sk "$OUT/python" | awk '{printf "python tree before pruning: %.1f MB\n", $1 / 1024}'
# 「[Fable 5.2] lib64 is python313's link to lib, and cp -RL copied lib through it a second time.」
rm -rf "$OUT/python/lib64"
STDLIB="$OUT/python/lib/python3.13"
find "$OUT/python" -name __pycache__ -type d -prune -exec rm -rf {} +
find "$OUT/python" -name '*.pyc' -type f -delete
find "$STDLIB/site-packages" -name tests -type d -prune -exec rm -rf {} +
rm -rf "$STDLIB"/test "$STDLIB"/idlelib "$STDLIB"/tkinter "$STDLIB"/turtledemo \
    "$STDLIB"/ensurepip "$STDLIB"/pydoc_data "$STDLIB"/config-3.13-*
rm -rf "$OUT/python/include" "$OUT/python/share"
# 「[Fable 5.2] bin/ keeps the interpreter; a script there names a store path in its #!.」
for exe in "$OUT"/python/bin/*; do
    is_elf "$exe" || rm -f "$exe"
done
find "$OUT/python" \( -name '*.a' -o -name '*.h' \) -type f -delete
while IFS= read -r -d '' f; do
    is_elf "$f" && strip --strip-unneeded "$f"
done < <(find "$OUT/python" -type f -name '*.so*' -print0)
du -sk "$OUT/python" | awk '{printf "python tree after pruning: %.1f MB\n", $1 / 1024}'

# 「[Fable 5.2] Compiled extensions carry store paths exactly as the top-level libraries do,」
# 「[Fable 5.2] and DT_RUNPATH does not cover a library's own dependencies, so each gets its」
# 「[Fable 5.2] own $ORIGIN rather than inheriting the executable's.」
ext=0
while IFS= read -r so; do
    copy_store_libs "$so" > /dev/null
    own=""
    while IFS= read -r entry; do
        case "$entry" in '$ORIGIN'*) own="${own:+$own:}$entry" ;; esac
    done < <(patchelf --print-rpath "$so" | tr ':' '\n')
    # 「[Fable 5.2] Where the packed libraries are from where this module sits: an extension」
    # 「[Fable 5.2] of the standard library and one of a package are not equally deep.」
    packed=$(realpath --relative-to="$(dirname "$so")" "$OUT/lib")
    patchelf --set-rpath "${own:+$own:}"'$ORIGIN:$ORIGIN/'"$packed" "$so"
    ext=$((ext + 1))
done < <(find "$OUT/python" -name '*.so' -type f)
if [ "$ext" -eq 0 ]; then
    echo "no native extensions found: the python tree did not copy" >&2
    exit 1
fi
echo "python: patched $ext native extensions"

bins=0
for exe in "$OUT"/python/bin/*; do
    [ -f "$exe" ] || continue
    is_elf "$exe" || continue
    copy_store_libs "$exe" > /dev/null
    patchelf --set-interpreter "$INTERP" \
             --set-rpath '$ORIGIN/../lib:$ORIGIN/../../lib' "$exe"
    bins=$((bins + 1))
done
if [ "$bins" -eq 0 ]; then
    echo "no interpreter in $OUT/python/bin" >&2
    exit 1
fi
echo "python: patched $bins executables"

for lib in "$OUT"/lib/*; do
    patchelf --set-rpath '$ORIGIN' "$lib"
done
du -sk "$OUT" | awk '{printf "tree: %.1f MB\n", $1 / 1024}'

patchelf \
    --set-interpreter "$INTERP" \
    --set-rpath '$ORIGIN/lib' \
    "$OUT/qntx-chronopy-plugin.bin"

# 「[Fable 5.2] The handler the plugin serves comes with the build, beside the binary that」
# 「[Fable 5.2] pyre reads handlers/<name>.py from, so the plugin's record names no」
# 「[Fable 5.2] namespace and nothing is attested for it.」
HANDLER="$(dirname "$0")/../handlers/chart.py"
[ -f "$HANDLER" ] || { echo "no handler to carry at $HANDLER" >&2; exit 1; }
mkdir -p "$OUT/handlers"
install -m 0644 "$HANDLER" "$OUT/handlers/chart.py"
echo "handler: carried chart.py"

# 「[Fable 5.2] Replaces nix's wrapper, which names store paths.」
cat > "$OUT/qntx-chronopy-plugin" <<'LAUNCHER'
#!/bin/sh
HERE=$(dirname "$(readlink -f "$0")")
PYTHONHOME="$HERE/python"
PYTHONPATH="$HERE/python/lib/python3.13:$HERE/python/lib/python3.13/site-packages"
export PYTHONHOME PYTHONPATH
exec "$HERE/qntx-chronopy-plugin.bin" --name chronopy "$@"
LAUNCHER
chmod 0755 "$OUT/qntx-chronopy-plugin"

echo "packaged $OUT/qntx-chronopy-plugin"
