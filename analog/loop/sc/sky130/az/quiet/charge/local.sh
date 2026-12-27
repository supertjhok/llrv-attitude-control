#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1
export NGSPICE="$HOME/.cache/llrv-noise-b077/bin/ngspice"
export SKY130A=${SKY130A:-$HOME/.ciel/sky130A}
case "${1:-check}" in
  run)
    if [[ ! -x "$NGSPICE" ]]; then bash ../build.sh; fi
    if [[ ! -f ../runs/opt5120/full.npz ]]; then bash ../local.sh run; fi
    mkdir -p runs
    for t in charge400 tune study400 probes400 timing designs compare holds resolution sensitivity cascade events confirm retime results mission plot; do
      python3 -u "$t.py"
    done
    python3 checks.py
    python3 forkcheck.py
    ;;
  check) ;;
  *) echo 'Choose run or check'; exit 2 ;;
esac
python3 -m unittest -v test_charge
