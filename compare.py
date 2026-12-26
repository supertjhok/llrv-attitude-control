"""Check the port against reference/ traces from reference_models.m (optional)."""
import argparse
import csv
from bisect import bisect_right
from pathlib import Path
from llrv import Parameters, simulate


def check(path, pilot, dt):
    with path.open(newline="") as f:
        times, values = zip(*((float(t), float(y)) for t, y in csv.reader(f)))
    stop = 100 if pilot else 10
    if times[0] != 0 or times[-1] < stop or any(a > b for a, b in zip(times, times[1:])):
        raise ValueError("Incomplete or unordered reference times")
    worst = 0.0
    for s in simulate(Parameters(pilot=pilot), duration=stop, dt=dt):
        i = bisect_right(times, s.time_s) - 1
        expected = values[i]
        if times[i] < s.time_s:
            fraction = (s.time_s - times[i]) / (times[i+1] - times[i])
            expected += fraction * (values[i+1] - values[i])
        actual = s.attitude if pilot else s.rate
        worst = max(worst, abs(expected - actual))
    print(f"{path.name}: max absolute difference = {worst:.9g} at dt={dt:g} s")
    return worst


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, nargs="?", default=Path("reference"))
    parser.add_argument("--dt", type=float, default=.0005)
    options = parser.parse_args()
    attitude = check(options.directory / "pilot.csv", True, options.dt)
    rate = check(options.directory / "rate.csv", False, options.dt)
    if attitude > 0.0005 or rate > 0.00001:
        raise SystemExit("Trace error exceeds regression limits")
