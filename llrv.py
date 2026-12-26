"""Single-axis MIT 16.895J LLRV model, ported from the May 2005 Simulink blocks.

All signals are normalized. This teaching model does not simulate a landing.
"""
import argparse
import csv
from collections import deque
from dataclasses import dataclass, fields
from math import copysign, expm1, isfinite
from pathlib import Path
from typing import Iterator, NamedTuple


@dataclass(frozen=True)
class Parameters:
    pilot: bool = True
    step_time: float = 1.0
    command: float = 1.0
    command_gain: float = 1.0  # rate-only diagram
    pilot_gain: float = 2.0
    position_gain: float = 1.0
    velocity_gain: float = 2.0
    reaction_delay: float = 0.1
    stick_dead_zone: float = 0.2
    stick_offset: float = 0.2
    stick_slope: float = 1.0
    gyro_gain: float = 1.0
    filter_tau: float = 0.04
    threshold: float = 0.2
    valve_delay: float = 0.04
    rocket_tau: float = 0.05
    torque_over_inertia: float = 1.0

    def __post_init__(self):
        if any(not isfinite(getattr(self, f.name)) for f in fields(self)):
            raise ValueError("Model parameters must be finite")
        if min(self.filter_tau, self.rocket_tau) <= 0:
            raise ValueError("Time constants must be positive")
        if min(self.stick_dead_zone, self.stick_offset, self.threshold) < 0:
            raise ValueError("Dead bands and offsets cannot be negative")


class Sample(NamedTuple):
    time_s: float
    command: float
    attitude: float
    rate: float
    stick: float
    rate_error: float
    filtered_error: float
    thruster: int
    valve: int
    rocket: float


def stick(value: float, p: Parameters) -> float:
    """Dead Zone followed by Coulomb & Viscous Friction (sign(0) = 0)."""
    remaining = abs(value) - p.stick_dead_zone
    if remaining <= 0:
        return 0.0
    return copysign(1.0, value) * (p.stick_slope * remaining + p.stick_offset)


def relay(error: float, threshold: float) -> int:
    """The two opposed non-hysteretic relays, with zero output at equality."""
    return int(error > threshold) - int(error < -threshold)


def ticks(seconds: float, dt: float) -> int:
    if not isfinite(seconds) or seconds < 0:
        raise ValueError("Times must be finite and nonnegative")
    n = round(seconds / dt)
    if abs(n * dt - seconds) > 1e-9:
        raise ValueError(f"{seconds:g} s is not a multiple of dt={dt:g} s")
    return n


def mean_stick(a: float, b: float, p: Parameters) -> float:
    """Mean stick demand for a linear pilot input from a to b.

    At breakout the stick output jumps. Integrate active fractions explicitly
    so the transition does not have to wait for the next grid point.
    """
    if a == b:
        return stick(a, p)
    lo, hi = sorted((a, b))
    z = p.stick_dead_zone
    if lo > z or hi < -z:
        return stick((lo + hi) / 2, p)
    if lo >= -z and hi <= z:
        return 0.0
    pos = max(hi - z, 0.0)
    neg = max(-z - lo, 0.0)
    return (pos - neg) * (p.stick_offset + p.stick_slope * (pos + neg) / 2) / (hi - lo)


def jet_segments(a: float, b: float, threshold: float):
    """Fractions of a step spent in each relay state, in chronological order."""
    cuts = [0.0, 1.0]
    if a != b:
        for level in (-threshold, threshold):
            if min(a, b) < level < max(a, b):
                cuts.append((level - a) / (b - a))
    cuts.sort()
    for start, stop in zip(cuts, cuts[1:]):
        if stop > start:
            middle = a + (b - a) * (start + stop) / 2
            yield stop - start, relay(middle, threshold)


def simulate(p: Parameters = Parameters(), *, duration: float | None = None,
             dt: float = 0.0005) -> Iterator[Sample]:
    """Yield inclusive samples. Delay buffers have zero prehistory.

    The current command is evaluated before advancing the continuous states.
    Delays and the step time must be integer multiples of the time step.
    """
    if not isfinite(dt) or dt <= 0:
        raise ValueError("dt must be finite and positive")
    if duration is None:
        duration = 200.0 if p.pilot else 10.0
    last = ticks(duration, dt)
    start = ticks(p.step_time, dt)
    reaction = ticks(p.reaction_delay, dt)
    valve = ticks(p.valve_delay, dt)
    if not valve or (p.pilot and not reaction):
        raise ValueError("The modeled transport delays must span at least one step")
    # Queue both ends of each continuous interval. Target steps are right-continuous.
    pilot_history = deque([(0.0, 0.0)] * reaction) if p.pilot else None
    valve_history = deque([(0.0, 0.0)] * valve)
    tau = p.rocket_tau
    alpha = -expm1(-dt / tau)
    beta = -expm1(-dt / p.filter_tau)
    attitude = rate = filtered = rocket = 0.0
    for i in range(last + 1):
        target = p.command if i >= start else 0.0
        gyro = p.gyro_gain * rate
        if pilot_history is not None:
            pilot_start = p.pilot_gain * (target - p.position_gain * attitude
                                          - p.velocity_gain * gyro)
            a, b = pilot_history.popleft()
            demand = stick(a, p)
            average = mean_stick(a, b, p)
        else:
            average = demand = p.command_gain * target
        jet = relay(filtered, p.threshold)
        left, right = valve_history.popleft()
        drive = relay(left, p.threshold)
        yield Sample(i * dt, target, attitude, rate, demand, demand - gyro,
                     filtered, jet, drive, rocket)

        # Interpolate each delayed relay crossing. For constant valve u the
        # rocket output is u + (rocket(0)-u) exp(-t/tau). Integrate twice.
        initial_rate = rate
        segments = (((1.0, drive),) if drive == relay(right, p.threshold)
                    else jet_segments(left, right, p.threshold))
        for fraction, u in segments:
            h = dt * fraction
            decay = alpha if fraction == 1.0 else -expm1(-h / tau)
            w = tau * decay
            delta = rocket - u
            attitude += rate * h + p.torque_over_inertia * (
                u * h * h / 2 + delta * tau * (h - w))
            rate += p.torque_over_inertia * (u * h + delta * w)
            rocket -= decay * delta

        # Midpoint forcing for the first-order electrical filter.
        mean_gyro = 0.5 * p.gyro_gain * (initial_rate + rate)
        updated = filtered + beta * (average - mean_gyro - filtered)
        valve_history.append((filtered, updated))
        filtered = updated
        if pilot_history is not None:
            pilot_end = p.pilot_gain * (target - p.position_gain * attitude
                                        - p.velocity_gain * p.gyro_gain * rate)
            pilot_history.append((pilot_start, pilot_end))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("pilot", "rate"), default="pilot")
    parser.add_argument("--duration", type=float, help="seconds (default: model stop time)")
    parser.add_argument("--dt", type=float, default=0.0005)
    parser.add_argument("--command", type=float, default=1)
    parser.add_argument("--pilot-gain", type=float, default=2)
    parser.add_argument("--velocity-gain", type=float, default=2)
    parser.add_argument("--output", type=Path, help="optional full-resolution CSV")
    args = parser.parse_args()
    try:
        p = Parameters(pilot=args.mode == "pilot", command=args.command,
                       pilot_gain=args.pilot_gain, velocity_gain=args.velocity_gain)
        trajectory = simulate(p, duration=args.duration, dt=args.dt)
        first = next(trajectory)
    except ValueError as exc:
        parser.error(str(exc))
    from contextlib import nullcontext
    with (args.output.open("w", newline="", encoding="utf-8")
          if args.output else nullcontext()) as out:
        writer = csv.writer(out) if out else None
        if writer:
            writer.writerow(Sample._fields)
            writer.writerow(first)
        last = first
        for last in trajectory:
            if writer:
                writer.writerow(last)
    print(f"{args.mode}, t={last.time_s:g} s, attitude={last.attitude:.7f}, rate={last.rate:.7f}")


if __name__ == "__main__":
    main()
