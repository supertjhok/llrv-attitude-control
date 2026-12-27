#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1
export SKY130A=${SKY130A:-$HOME/.ciel/sky130A}
export NGSPICE="$HOME/.cache/llrv-noise-b077/bin/ngspice"
case "${1:-check}" in
  run)
    if [[ ! -x "$NGSPICE" ]]; then bash ../../../build.sh; fi
    for study in design refine selective noise final controls checkpoints calibrate fine_noise resolve; do
        python3 -u "$study.py"
    done
    NGSPICE="${FAST_NGSPICE:?Set FAST_NGSPICE to the accelerated build from ../build_fast.sh}" python3 native.py
    python3 chart.py
    ;;
  check) ;;
  *) echo 'Choose run or check'; exit 2 ;;
esac
python3 -m unittest -v test_rev2
