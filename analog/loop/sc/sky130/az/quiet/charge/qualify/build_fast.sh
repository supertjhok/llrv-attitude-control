#!/bin/bash
# Build only the fork change, without the diagnostic instrumentation.
set -eo pipefail
cd "${NGSOURCE:-/mnt/c/dev/ngspice}"
mkdir -p "$HOME/.cache"
b=$(mktemp -d "$HOME/.cache/llrv-sep-XXXXXXXX")
echo "$b"
git -c safe.directory="$PWD" archive 3af3d5664575fad097c69776dee6f909b49ff16f | tar -xf - -C "$b"
cd "$b"
(./autogen.sh && ./configure --without-x --disable-debug --disable-openmp --prefix="$b/install" CFLAGS=-O2 && make -j12 && make install) >build.log 2>&1 || { tail -30 build.log; exit 1; }
install/bin/ngspice -v
python3 tests/pss_stability.py "$b/install/bin/ngspice" --klu >stability.log 2>&1 || { tail -50 stability.log; exit 1; }
tail -6 stability.log
