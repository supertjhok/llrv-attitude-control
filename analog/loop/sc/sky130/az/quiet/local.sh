#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1
export NGSPICE=$HOME/.cache/llrv-noise-b077/bin/ngspice
export SKY130A=${SKY130A:-$HOME/.ciel/sky130A}
case "${1:-check}" in
    check) python3 -m unittest -v test_quiet ;;
    run)
        test -f "$SKY130A/libs.tech/ngspice/sky130.lib.spice"
        if [[ ! -x "$NGSPICE" ]]; then bash build.sh; fi
        mkdir -p runs
        for t in lab timegrid screen run_grid select400 extra loads final400 fine alignment low verify400 tn budget system400 stats plot400; do
            echo "$t"
            python3 -u "$t.py"
        done
        python3 -m unittest -v test_quiet ;;
    *) echo 'Choose run or check'; exit 2 ;;
esac
