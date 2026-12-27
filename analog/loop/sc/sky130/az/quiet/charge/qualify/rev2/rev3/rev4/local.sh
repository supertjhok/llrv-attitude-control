#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1
export SKY130A=${SKY130A:-$HOME/.ciel/sky130A}
export NGSPICE=${NGSPICE:-$HOME/.cache/llrv-noise-b077/bin/ngspice}
export PSSTRACE=1
case "${1:-check}" in
    run|noise)
        test -x "$NGSPICE"
        if [[ "$1" == run ]]; then
            for s in probe4 transfer bench4 restart flush final4 equalize production; do
                python3 -u "$s.py"
            done
            python3 -u tune4.py
            python3 -u tune4.py equal
            python3 -u export4.py smoke
        fi
        for p in 2560 5120 10240; do
            python3 -u budget4.py ref "$p"
            for c in clock settled final; do
                python3 -u orbit4.py "$c" "$p"
            done
        done
        python3 -u budget4.py ref 2560 check
        python3 report4.py
        python3 verify_orbits.py ;;
    report) python3 report4.py ;;
    check) ;;
    *) echo 'Choose run, noise, report or check'; exit 2 ;;
esac
python3 -m unittest -v test_rev4
