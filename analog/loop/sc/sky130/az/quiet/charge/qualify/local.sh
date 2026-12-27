#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1
export SKY130A=${SKY130A:-$HOME/.ciel/sky130A}
export NGSPICE="$HOME/.cache/llrv-noise-b077/bin/ngspice"
case "${1:-check}" in
  run)
    if [[ ! -x $NGSPICE ]]; then bash ../../build.sh; fi
    python3 models.py
    for script in screen verify timing_margin stacked retry devices; do
        python3 -u "$script.py"
    done
    python3 joint.py 1280 4
    python3 joint.py 2560 8
    python3 joint.py 5120 8
    python3 statistics400.py
    python3 figure.py
    ;;
  fork)
    bash fork_tests.sh "${2:?Give the isolated ngspice executable path}"
    NGSPICE="$2" python3 speed.py
    ;;
  check) ;;
  *) echo 'Choose check, run or fork'; exit 2 ;;
esac
python3 -m unittest -v test_qualify
