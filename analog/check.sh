#!/usr/bin/env bash
# Each generation has its own module names, so use isolated test processes.
set -euo pipefail
cd "$(dirname "$0")/.."
export OPENBLAS_NUM_THREADS=1
export SKY130A=${SKY130A:-$HOME/.ciel/sky130A}
export NGSPICE=${NGSPICE:-$HOME/.cache/llrv-noise-b077/bin/ngspice}
failed=0
while IFS= read -r dir; do
    echo "Checking $dir"
    (cd "$dir" && python3 -m unittest -q) || failed=1
done < <(printf '.\n'; find analog -type d \( -name runs -o -name work -o -name vendor -o -name build \) -prune -o -type f -name 'test_*.py' -printf '%h\n' | sort -u)
exit "$failed"
