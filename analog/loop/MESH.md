# Does LTspice stepping explain the firing drift?

**It affects absolute timing and can even change the sign of a very small residual. The large benefit from compensation survives step refinement.** The main stochastic sweep used a separate, fixed-step simulation. This experiment isolates numerical effects in the independent LTspice check.

[Fine-step 200× deck](precision_200.cir) · [24 LTspice runs](mesh.csv) · [Matched comparisons](mesh_paired.csv) · [Fixed-step reference](mesh_reference.csv) · [Design report](OPTIMIZATION.md)

![Convergence of absolute and relative firing times](mesh.png)

## Three controls at 200×

1. Ideal integrators with the same controller and transport delays.
2. Selected four-OPA189 circuit with the 12.5 and 28 pF input capacitors.
3. The same circuit with those capacitors reduced to 1 aF, effectively removing them.

These are noise-free nominal runs. The third control isolates just the capacitors. It differs from the earlier OPA828 design used as the speed-sweep baseline. All times in these tables are in **model units**. Divide by 200 for physical seconds on the bench. The ideal comparison here is within LTspice, with the same settings on both circuits. The 32 kHz reference uses a separate solver for each corresponding plant.

| Maximum step (µs) | Tripdt (µs) | Compensated firing 230 error vs fixed grid (µs) | Compensated minus ideal (µs) | Improvement over no compensation (ms) |
|---:|---:|---:|---:|---:|
| 1,000 | 0.2 | −175.11 | −8.71 | 8.44467 |
| 500 | 0.2 | −76.26 | −12.93 | 8.43842 |
| 250 | 0.2 | −14.04 | −6.60 | 8.43437 |
| 125 | 0.2 | −3.83 | +1.01 | 8.42933 |
| 62.5 | 0.2 | −15.24 | −25.94 | 8.42989 |
| 500 | 0.02 | −50.30 | −14.99 | 8.44095 |
| 125 | 0.02 | −4.66 | −13.03 | 8.43894 |
| 62.5 | 0.02 | −4.15 | −13.99 | 8.43900 |
| Fixed 31.25 | — | 0 by definition | −13.77 | 8.43945 |

Negative timing error means an early opening. Improvement is the opening of the uncompensated version minus that of the compensated version. The small −14 µs shift is nominal, separate from variation between builds and within runs. It is far smaller than the spread of the last firing in the tolerance study.

## How much comes from picking a point on the trace?

[mesh_spice.py](mesh_spice.py) reads uncompressed double-precision timestamps, uses the interpolated midpoint of each delayed electrical valve edge and independently interpolates the upstream filter at ±0.2 before adding the 40 ms valve delay. It checks event directions on 460 transitions including the closing in the guard interval. The trapezoidal solver and relative tolerance of 10⁻⁶ stay fixed. Tripdt is applied to the behavioral sources alongside their voltage-change criteria.

For the optimized 500 µs, 0.2 µs case, the median interval was 500 µs, the tenth percentile was 1.84 µs and the largest interval bracketing a valve edge was 0.122 µs. Across all 24 runs, selecting the first sample after the edge in place of interpolation moved any single recorded edge by less than 0.20 µs. At the tightest settings on the compensated circuit the largest difference between the valve midpoint and the independently delayed threshold crossing was 0.011 µs. That is far too small to account for the absolute differences by itself. Integration and interpolation errors can affect the feedback history and accumulate over many switches. This test measures their combined effect. It does not uniquely attribute that effect to variable spacing alone.

The separate fixed-step solver also has discretization error. With its original 500 µs grid the ideal last opening is 99.9519210 s, about 396 µs later than on the 31.25 µs grid. The corresponding change in the **paired** compensation benefit is only 5.48 µs. Between the 62.5 and 31.25 µs reference grids the ideal time changes by 1.57 µs and the benefit by 0.049 µs. The finest grid is a numerical reference with finite error.

## Practical settings

For comparing small residuals, use [precision_200.cir](precision_200.cir) with 62.5 µs maximum model step and 0.02 µs model tripdt, equivalent to 312.5 ns and 100 ps on this bench clock. Match both settings between designs. The output has about 2.32 million accepted points. For screening the original 500 µs limit captured the millisecond-scale effect but the exact sign of residual errors needs a convergence check. A smaller maximum step alone did not ensure monotone convergence.

Run **python mesh_spice.py** followed by **python mesh_report.py** in this folder to reproduce the comparison. The solver writes batch scratch files under the parent's runs directory.
