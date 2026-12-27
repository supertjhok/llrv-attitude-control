#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p runs
src=${NGSOURCE:-/mnt/c/dev/ngspice}
rev=b077f4ff69a71b772476c69969a4d4ff89f92290
tmp=$(mktemp -d)
root=$HOME/.cache/llrv-noise-b077
echo "$tmp" > runs/work
git -C "$src" archive "$rev" | tar -xf - -C "$tmp"
python3 instrument.py "$tmp/src/spicelib/analysis/dcpss.c"
(cd "$tmp" && ./autogen.sh && ./configure --without-x --disable-debug --disable-openmp --prefix="$root" CFLAGS=-O2 && make -j12 && make install) >runs/build.log 2>&1 || { tail -25 runs/build.log; exit 1; }
"$root/bin/ngspice" -v
