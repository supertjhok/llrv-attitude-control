#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1
export SKY130A=${SKY130A:-$HOME/.ciel/sky130A}
export NGSPICE=${NGSPICE:-$HOME/.cache/llrv-noise-b077/bin/ngspice}
case "${1:-check}" in
    run)
        test -x "$NGSPICE"
        for script in characterize banktest dac spot measure nominal sized baseline trim remap nonlinear decks physical cold_check inplace report; do
            python3 -u "$script.py"
        done ;;
    check) ;;
    *) echo 'Choose run or check'; exit 2 ;;
esac
python3 -m unittest -v test_rev3
