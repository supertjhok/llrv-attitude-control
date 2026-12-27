# SKY130 revision 4 · low-power calibration at 400 kHz

[Single stage](cell4.cir) · [Two stages](rev4.cir) · [Revision 3B](../README.md) · [Measurements](production.csv) · [Noise budget](bands.csv) · [Device ranking](instances.csv)

**Keep the new ladder and clear both feedback and common-mode memory.** At nominal midscale the ladder saves 24.5 µW per cell. Calibration contributes about 5.4 µV RMS at the sampled differential output, equivalent to 0.31% of total variance. The next design constraint is the available trim range at cold.

![DAC power, reset stress tests and noise decomposition](comparison.png)

## Why the power saving survives the noise test

[Implementation](circuit.py) · [Matched DC points](transfer.csv) · [32-cycle controls](macro4.csv)

The complementary 10-bit ladders now use 42 SKY130 xhigh poly sections of width 0.35 µm. The horizontal and bit lengths are 120 and 240 µm, with 240.1 µm termination and one 59 µm series section per arm. Each driver uses 1.5/3 µm NMOS/PMOS at 0.30 µm length. The existing 1.6 µm high-poly shunt and 1 pF MIM bypass remain at each output. The larger ladder resistance saves static power while the shunt still sets most of the output impedance. The area and routing of the longer resistors require layout checks.

| TT, 1.8 V, 27 °C | 3B | 4 |
|---|---:|---:|
| DC DAC bench including registers at 512 | 27.636 µW | 3.150 µW |
| DC DAC bench including registers at 725 | 86.315 µW | 10.065 µW |
| 32-cycle cell, changing DAC only | 205.83 µW | 181.58 µW |
| Differential endpoint magnitude | 4.373 mV | 4.365 mV |

The 32-cycle control compares [3B](../physical.csv) with the DAC-only row in macro4.csv, without the new reset. The final design uses a separate 17-cycle active window after four reset periods. All DC and final transient tests use nonlinear PDK poly. Supply power excludes external phase generation, reference generation, trim estimation and readout.

| Final cell at DAC 512, bank 146 | Active µW | DAC µW | Gain error, ppm | Recovery error, ppm |
|---|---:|---:|---:|---:|
| TT 1.80 V, 27 °C | 181.35 | 3.14 | −380 | 0.70 |
| SS 1.62 V, −40 °C | 147.07 | 2.74 | −87 | 0.55 |
| SS with estimated RC | 147.11 | 2.74 | −136 | 0.97 |
| FS 1.98 V, 125 °C with estimated RC | 265.37 | 3.63 | −1332 | 58.61 |

[Bench](bench4.py) uses a 5 ns maximum step and reads at 0.90 T. Recovery is the larger of two held-state errors at 0.499 T relative to the previous sample, normalized to 360 mV. The 100 ppm criterion passes at these points. The [paired deck](rev4.cir) specifies 48 active clocks. Its [two-clock smoke test](pair.csv) reached normalized rate 0.00099961 and angle 7.366 × 10⁻⁷. Long-run cascade behavior remains unchecked.

**Trim range changes with temperature and process.** The SS endpoint falls from ±4.060 to ±3.545 mV and FS rises from ±4.580 to ±5.502 mV. Check per-die coverage before adopting a fixed scale. The 511→512 step was positive on four tested mismatch seeds, with +3.23 µV on seed 302 where the old standalone ladder gave −26.77 µV. This small sample cannot establish monotonicity. Measure a neighborhood of codes in the actual cell.

## Reset and calibration

The external timing sequence drives on-chip CMOS buffers, latches and transmission gates. The controller must supply valid words and inhibit normal phase transitions during reset. This is an externally scheduled reset with transistor-level clearing devices.

1. Assert reset and precharge. Capture 22 bits, close write at 400–402 ns and invert the data pins at 550–552 ns in the transient test.
2. Clamp the midpoint, tap, plate, bottom and outputs to common mode. Short each feedback capacitor with a 4/8 µm low-threshold transmission gate and connect the sense node to both clamped outputs.
3. Release precharge at 3.75 T (9.375 µs) over 2 ns. Start the phase schedule at 4 T, release reset at 4.06 T and sample at 4.90 T (12.25 µs). The first 10 µs cost 1.805 nJ at TT.

[One-period test](reset.csv) · [Sizing](flush.csv) · [Feedback clear alone](final4.csv) · [Both clears](equal.csv)

With mismatch seed 302, initial opposite ±180 mV per-arm preloads removed by 105 ns left 51.94 mV between first samples after the one-period scheme. Four periods and feedback clearing reduced that gap to 0.20 nV, but changing simulator initialization still moved the first sample by 11.07 µV. Equalizing the common-mode sense capacitor reduced the latter difference to 0.94 nV. The four final starts span **2.15 nV** around an **8.80 µV offset**. This deterministic spread excludes stochastic reset noise and is subject to numerical tolerances.

[Training](production.csv) at full levels on that seed selected [DAC 687](eq_codes4.csv) and bank 141. The loaded reference reached 1485.45 µV for a target of 1486.62 µV. On a fresh run at 60% packet and 70% hold levels, the [untrimmed](eq_untrimmed.csv) and [trimmed](eq_trimmed.csv) zero-input increments were 745 and 1.59 nV per clock. The fitted hold intercept fell from 744 to 1.46 nV per clock. After applying the training gain externally the remaining gain error was −16.3 ppm. Active power was 182.07 µW with this code. These are deterministic simulations for one seed. A practical estimator needs an averaging budget.

## Periodically switched noise

[3B deck](noise3b.cir) · [4 deck](noise4.cir) · [PSS export](orbit4.py) · [Periodic adjoint](adjoint4.py) · [Source assignment](budget4.py)

One stage at zero signal, TT, 1.8 V, 27 °C, held DAC 512 and bank 146. Values are differential output µV RMS sampled at 0.90 T on the 10,240-phase grid. Contributions are grouped by originating device, with the entire loaded circuit present. Only disjoint groups add in variance.

| Circuit or source | 1.96–19.6 Hz | 19.6 Hz–196 kHz | Full band |
|---|---:|---:|---:|
| Revision 2 | 42.06 | 87.55 | 97.13 |
| Revision 2 plus clock buffers | 42.09 | 87.53 | 97.12 |
| 3B total | 42.15 | 87.53 | 97.15 |
| 4 total | 42.37 | 87.49 | 97.21 |
| 3B calibration | 5.160 | 1.814 | 5.469 |
| 4 calibration | 5.124 | 1.801 | 5.431 |
| 4 DAC and bit drivers | 3.880 | 1.381 | 4.118 |
| 4 bank | 3.346 | 1.157 | 3.540 |
| 4 holding registers | 0.000046 | 0.000028 | 0.000054 |
| 4 precharge devices and driver | 0.040 | 0.040 | 0.056 |
| 4 other local clock drivers | 0.000026 | 0.000080 | 0.000084 |

Suppressing just the DAC, bank and register sources mathematically gives √(97.207² − 5.431²) = 97.055 µV RMS. Restoring them raises RMS by **0.152 µV** with loading fixed. They account for 1.46% of variance in the lowest decade. Physically changing circuitry also changes core transfer and noise. The measured total shift from 3B to 4 is only +0.055 µV and is too small to claim a resolved penalty.

The two 2.37 kΩ shunts contribute 2.905 µV each, together 99.5% of modeled DAC variance. The four bit-7 selector devices contribute about 61% of bank variance at word 146. Reducing shunt impedance would cost drive current for the same span. Given the small overall contribution, first verify cold coverage and resistor excess noise.

| Phases per clock | 3B total | 4 total | 3B calibration | 4 calibration |
|---:|---:|---:|---:|---:|
| 2,560 | 92.41 | 92.46 | 5.152 | 5.126 |
| 5,120 | 94.47 | 94.52 | 5.439 | 5.401 |
| 10,240 | 97.15 | 97.21 | 5.469 | 5.431 |

The last refinement moved calibration by 0.030 µV (0.55%) and total by 2.68 µV, mainly below 19.6 Hz. Absolute low-frequency convergence remains open. The fine-grid comparison is an estimate.

The local ngspice fork solves the periodic operating point and exports conductance, charge Jacobian and device noise by phase. Its 40 kHz sampled 13-sideband result checks source reconstruction to 2 ppm relative tolerance. The broadband calculation separately propagates a charge-form BDF2 adjoint, closes its two-step boundary with a Krylov projection and folds white and frequency-dependent sources on each grid. The 41 log-spaced frequencies use Simpson integration in log frequency with the frequency Jacobian. All 12 operating points passed the normalized residual limit of 1. The maximum allowed relative adjoint boundary error is 10⁻⁶. Against the original full map at four frequencies on revision 2 at 2,560 phases, the largest sum of absolute per-source PSD differences divided by total PSD was 2.70 × 10⁻⁶.

**Model limits.** Noise decks retain MOS devices and process MIM capacitors. They replace the behavioral poly macros with explicit noisy resistors using nominal near-bias resistance and estimated capacitance. This captures thermal noise but omits excess poly noise. The full programmable decks merge zero-volt rail probes and use KLU with gmin 10⁻¹² S versus 10⁻¹⁴ S in the two controls. The held-code analysis excludes programming, one-shot reset kT/C, external jitter, reference and supply noise, extracted layout and interstage correlations. Noise at other codes and corners remains unqualified.

## Reproduce locally

Use the [parent build](../../../../../build.sh) for diagnostic ngspice b077f4ff and the existing SKY130A environment in WSL. Run the following from this directory.

* `bash local.sh check` verifies netlists, saved measurements and per-source variance. In the original simulation environment, `python3 verify_orbits.py` also checks deck hashes, operating-point residuals and source names against cached ngspice exports.
* `bash local.sh report` regenerates the chart and tables from local spectra.
* `bash local.sh noise` repeats the four noise cases at three resolutions, reusing hashed PSS exports under `quiet/runs`. Use a fresh runs directory when changing models or simulator builds.
* `bash local.sh run` includes the nonlinear experiments, earlier reset controls, trim replay, paired smoke test and noise. Allow substantial RAM and time. The exported portable decks expect a local sky130A link and the parent ngspice settings.

Files named final4.csv and unprefixed trimmed.csv describe the intermediate feedback-only circuit. Use production.csv, equal.csv and eq_* for the selected circuit. Each spectral NPZ contains frequency in Hz, source names, group labels and one-sided output PSD in V²/Hz by source.
