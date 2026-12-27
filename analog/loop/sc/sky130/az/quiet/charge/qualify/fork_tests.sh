#!/bin/bash
set -euo pipefail
cd "${NGSOURCE:-/mnt/c/dev/ngspice}"
exe=${1:?Provide the full path to the uninstrumented test build}
pdk=${2:-/mnt/c/dev/ngspice-ext/noise-scope/sky130_release_0.1.0}
python3 tests/pss_stability.py "$exe" --klu --pdk "$pdk"
python3 tests/pss_stability.py "$exe" --pdk "$pdk"
python3 tests/parallel_rf.py "$exe" --serial
python3 tests/compare_events.py "$exe" --pdk "$pdk"
# Exercise the same reference comparisons with the feature explicitly on.
PYTHONPATH=tests python3 - "$exe" --pdk "$pdk" <<'PY'
import compare_events as e
simulate=e.simulate
def enabled(args,root,deck):
    log=simulate(args,root,deck.replace('.control\nrun','.control\nset pnoise_separable\nrun'))
    assert ('separable source laws enabled' in log)==('noisetype=sampled' in deck)
    return log
e.simulate=enabled
e.main()
PY
