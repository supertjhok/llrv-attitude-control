#!/usr/bin/env bash
# Reproducible WSL build and simulation, no cluster or remote packages.
set -euo pipefail
cd -- "$(dirname -- "$0")"
source_tree=${NGSOURCE:-/mnt/c/dev/ngspice}
commit=b077f4ff69a71b772476c69969a4d4ff89f92290
export SKY130A=${SKY130A:-$HOME/.ciel/sky130A}
test -f "$SKY130A/libs.tech/ngspice/sky130.lib.spice"
export OPENBLAS_NUM_THREADS=1
if [[ -z "${NGSPICE:-}" ]]; then
    root=${XDG_CACHE_HOME:-$HOME/.cache}/llrv-$commit
    if [[ ! -x "$root/bin/ngspice" ]]; then
        build=$(mktemp -d)
        git -C "$source_tree" archive "$commit" | tar -xf - -C "$build"
        (cd "$build" && ./autogen.sh && ./configure --without-x --disable-debug --disable-openmp --prefix="$root" CFLAGS=-O2 && make -j8 && make install) >"$build/build.log" 2>&1 || { tail -30 "$build/build.log"; exit 1; }
    fi
    export NGSPICE="$root/bin/ngspice"
fi
"$NGSPICE" -v
case "${1:-check}" in
    check) python3 -m unittest -v test_sky ;;
    az)
        cd az
        for task in bench tune validation chain sweep_noise bands refine limit transient wide pitch figures; do
            python3 "$task.py"
        done
        python3 -m unittest -v test_az ;;
    az-check) cd az; python3 -m unittest -v test_az ;;
    bench) python3 capacitors.py; python3 measure.py; python3 pair.py; python3 longrun.py; python3 steady.py; python3 release.py ;;
    mim) python3 validate_mim.py ;;
    project) python3 projection.py; python3 plot.py; python3 diagram.py ;;
    deck)
        case "${2:-}" in 200|500) ;; *) echo 'Choose 200 or 500'; exit 2;; esac
        loc=$(mktemp -d)
        ln -s "$(realpath "$SKY130A")" "$loc/sky130A"
        cp "pitch_$2.cir" "$loc/"
        printf '%s\n' 'set ngbehavior=hsa' 'set skywaterpdk' 'set ng_nomodcheck' 'set num_threads=1' 'option klu' > "$loc/.spiceinit"
        (cd "$loc" && "$NGSPICE" -b "pitch_$2.cir")
        echo "$loc/trace.dat" ;;
    *) echo 'Choose check, deck, bench, mim, project, az or az-check'; exit 2 ;;
esac
