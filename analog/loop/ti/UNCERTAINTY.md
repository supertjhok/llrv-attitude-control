# How robust is the phase correction?

[Interactive circuit and error budget](circuit.html) · [200× schematic](circuit.svg) · [Nominal study](README.md) · [All 13 speeds](uncertainty.csv) · [Direct LTspice checks](direct_checks.csv)

**Calibrate the time constants first. Then measure the phase of the assembled circuit.** At 200×, a 1% increase in the angle integration capacitor together with a 0.1% increase in the rate input resistor moves the final opening 42.3 model ms early. After gain calibration, tenths of a picofarad matter. In the example layout, accounting for the strays brings the 200× RMS error relative to ideal from 168 to 12 µs. Both results come from the nonlinear TI decks.

![Four-amplifier pitch circuit at 200 times real time](circuit.svg)

The schematic shows the modern pitch computer with ideal control electronics outside the drawing. Both noninverting inputs in each row are grounded. The first pair generates rate, the second integrates rate into attitude. The two switches reset the integration capacitors before the maneuver. Open the HTML file locally to vary the speed, inspect the complete controller netlist or save a nominal LTspice deck. Values are read from the same deck generator used in the study. The drawing rounds displayed numbers. Retain full precision for the calculations. The circuit is a simulation, with no PCB measurements.

## What the numbers mean

S is model seconds per bench second. A 100 s maneuver takes 100/S seconds of analog computation. Timing errors below use **model time**. Divide by S for physical time. Spread is the square root of the mean of the variances at 230 matched openings. The last opening has its own standard deviation. The angle statistic uses 20,001 points over the maneuver. Width uses the first 229 complete pulses.

Three effects should be kept separate.

1. The [nominal errors](closed_loop.csv) are deterministic differences from ideal. They depend on solver accuracy.
2. The **layout bias** is the change in the mean due to unbudgeted, positive stray capacitances. It can be estimated and corrected. Its sign matters.
3. The **spread** is the variation around the mean across builds and repeated runs. Static variations are fixed during a run. Only noise and reset charge change between repeats on the same board.

![Contributions to uncertainty across clock speeds and over the 230 openings](uncertainty.png)

### Estimated one-standard-deviation spread

Timing columns are in model µs. The combined columns include noise with a 200 Hz model bandwidth. The phase-trim column assumes an additional calibration on the assembled board. The table excludes both deterministic errors above. It describes a scenario with stated assumptions, not vendor-guaranteed production statistics.

| S | Bench time | Rate lag σ (bench ns) | Noise alone | Combined after gain trim | With phase trim too | Last opening σ before phase trim | Attitude σ before phase trim (°) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 100 s | 48.03 | 0.91 | 96.9 | — | 118 | 0.000530 |
| 5 | 20 s | 11.90 | 1.30 | 34.8 | — | 47.8 | 0.000407 |
| 20 | 5 s | 3.08 | 2.26 | 25.4 | 17.9 | 40.3 | 0.000106 |
| 50 | 2 s | 2.23 | 3.48 | 37.0 | 17.4 | 62.0 | 0.0000544 |
| 100 | 1 s | 2.26 | 4.92 | 68.6 | 18.3 | 118 | 0.0000550 |
| 200 | 500 ms | 2.29 | 6.95 | 135.8 | 21.3 | 235 | 0.0000889 |
| 500 | 200 ms | 2.23 | 10.97 | 329 | 34.6 | 569 | 0.000204 |
| 1,000 | 100 ms | 2.25 | 15.55 | 664 | 61.0 | 1,149 | 0.000408 |
| 2,000 | 50 ms | 1.68 | 19.39 | 1,006 | 208 | 1,728 | 0.000771 |
| 5,000 | 20 ms | 1.61 | 30.67 | 2,371 | 333 | 4,101 | 0.001526 |
| 10,000 | 10 ms | 1.64 | 43.53 | 4,835 | 592 | 8,371 | 0.003001 |

**A practical starting point is 100–200× with four OPA189s and adjustment on the finished board.** If only gains can be adjusted, 20–50× gives a smaller timing spread under these assumptions. At 2,000× A10 and A5 switch to OPA828. The assumed DC error envelope then raises the pulse-width spread from 6.4 µs at 1,000× to 73 µs at 2,000×. At 1× and 2× A1 uses OPA140. At slow speeds the high input resistances make even a small stray across an integrator input a significant source of lead. At 1×, 2× and 5× the example mean layout calls for a negative Ci15. Leave out that correction and redesign the phase network or reduce resistance. The idealized phase-trim estimates in the CSV at those speeds require a separate lag adjustment. Check the feasible flag.

### Which components matter?

At 200×, adding 0.2 pF across Ri10 contributes approximately **1.33 ns of lead**. Across Rf10 it contributes **0.66 ns of lag**. Across Ri5 it contributes **1.82 ns of lead**. The same capacitance can help or hurt depending on where it lands. At the oscillation frequency, an input capacitor contributes approximately −Ri ΔC to delay and a feedback capacitor contributes +Rf ΔC in the inverter. A given physical delay consumes S times as much model time. Its error accumulates over a long sequence of threshold decisions.

| Source | Assumed independent uniform variation | 200× opening spread (model µs) |
|---|---|---:|
| Gain calibration | ±0.1% resistors, ±1% integrating capacitors, then residual ±25 ppm per rate stage and ±5 ppm per angle stage | 16.02 |
| Ci10, Ci15, Cf10, Cf15 | ±0.2 pF each | 50.44 |
| PCB capacitance across components | 0–0.4 pF across each of the four input resistors and four feedback paths | 79.75 |
| PCB capacitance to ground | 0–2 pF per summing node and 0–5 pF per output | 0.002 |
| Amplifier lag | ±10% per pair of the inferred active part of the lag | 95.96 |
| Input offset and bias current | Independent signed room-temperature envelopes from the [part table](../../PERFORMANCE.md) | 4.86 |
| Noise including reset | 48 nonlinear replays, 0.01 Hz bench to 200 Hz model | 6.95 |

The two amplifier spread terms are external engineering assumptions. The TI models provide the loaded transfer, nominal operating points and noise spectra. They do not provide a population of process corners here. For example, excluding the active-lag assumption drops the 200× combined spread to about 96 µs. The tiny low-frequency result for capacitance to ground says little about phase margin or stability at high frequency. The study leaves the 10,000 s leakage time constants nominal and assumes no additional switch charge injection, dielectric absorption, temperature drift or controller noise.

### Direct full-circuit experiments

[Twenty-seven LTspice transients](direct_checks.csv) use the same 250 µs maximum model step, 0.02 µs tripdt, Gear and 10⁻⁴ relative tolerance as the matched references. Each uses the four unmodified TI models at ±15 V and 25 °C. All 460 transition directions match. The first table shows **changes in firing 230 relative to the retuned circuit at the same speed**, in model ms. Positive means later.

| Perturbation | 200× | 1,000× | 5,000× |
|---|---:|---:|---:|
| Ci10 +0.2 pF | −0.137 | −0.675 | −3.383 |
| Ci10 −0.2 pF | +0.135 | +0.676 | +3.381 |
| 0.2 pF across both integrator inputs | −0.185 | −0.865 | −4.068 |
| Ri1 +25 ppm | −0.109 | −0.108 | −0.109 |
| Cf1 +1% and Ri5 +0.1% | −42.306 | −42.299 | −42.300 |
| Mean PCB strays, no correction | −0.253 | −1.201 | −5.762 |

The next table compares **RMS opening errors against ideal** in model µs. For the example board, add 0.2 pF per bridge, 1 pF per summing node and 2.5 pF per output. Restore each integration RC product, then change the lead parts to cancel the estimated extra phase. The adjustments use only R and C values and round to 0.1 pF. The physical capacitors below exclude the PCB contribution.

| S | Original nominal pF | Adjusted pF | Nominal circuit | With PCB | With PCB and adjustment |
|---:|---:|---:|---:|---:|---:|
| 200 | 9.3 / 20.2 | 8.9 / 19.7 | 22.0 | 167.9 | 12.3 |
| 1,000 | 9.2 / 16.6 | 8.8 / 16.5 | 118.2 | 575.3 | 204.0 |
| 5,000 | 6.3 / 19.2 | 6.0 / 18.8 | 315.4 | 3,009.0 | 85.1 |

The corrected circuit sometimes benefits from a fortuitous cancellation of the nominal error. At 1,000× it still trails the nominal circuit. The adjusted parts apply only to this example layout. Measure the actual board before choosing the final parts. Small residuals still depend on adaptive integration, as shown in the [step study](README.md#numerical-checks).

## How the estimates were obtained

**Static variation.** [var_spice.py](var_spice.py) steps 22 external values on the loaded TI circuit at 1.162 S and 20 S Hz for all 13 designs. [propagate.py](propagate.py) takes central differences of complex log transfer for two-sided changes and one-sided differences from zero for added strays. Rate uses the A5 readout. Incremental angle uses the ratio of the A1 and A5 readouts. Real changes are fractional gains. Negative imaginary changes divided by angular frequency are equivalent delays. The first frequency supplies the projection. The second is a diagnostic in [component_slopes.csv](component_slopes.csv). These are local phase delays, not broadband transfer models.

The reduced feedback model uses q′ = (1 + gq)(T − τq T′) and θ′ = (1 + gθ)(q − τθ q′), where T is normalized thrust and times are model seconds. The original delayed pilot, dead zone, filtered relay, valve and rocket remain nonlinear. An 8 kHz central difference about ideal yields four waveform and switching-time derivatives. For each part, combine its gain and phase effects **before** squaring. Independent uniform half-ranges contribute their squared responses divided by three. The same perturbation acts throughout a trajectory. Differential RMS opening residuals against direct SPICE were below 2 µs in the 24 small-change tests. For the three untrimmed cases the discrepancy rose to about 0.30 ms on a 24.36 ms change.

**Calibration.** Set Ri to follow the measured Rf for each inverter, or inversely follow the measured integration capacitor. The tolerance on the input resistor is then replaced by the stated residual trim error. The example phase adjustment is ΔCi = (Rf ΔCf − Ri ΔCinput − Rint ΔCint,input) / Ri, using the inverter resistors and the following integrator input resistor. The separate statistical estimate for phase trim assumes enough adjustment to absorb board, small-capacitor and active-lag errors and restore gain, with ±0.05 pF residual equivalent at each lead. This is an optimistic target. The amplifier lag stress uses the bare pair’s fitted delay less the inverter Rf Cf term. DC envelopes are mapped to equivalent input drives. Neither is a measured distribution.

**Noise.** Three LTspice .noise runs per speed sample 0.001 Hz to 100 MHz. The first measures rate, the second isolates the downstream pair by connecting Ri15 and Ci15 to a noiseless source, and the third measures the whole angle path. Combining the first two spectra in quadrature after the loaded rate-to-angle transfer agrees with the third within 1.6% in amplitude over the checked range from 0.11 Hz. Angle noise inherited from rate is integrated once in the replay. It is not added as a second independent source.

Independent Gaussian spectral samples drive a nonlinear, reduced time-domain replay with 48 seeds per condition. Low-frequency integrator noise starts from reset, with kT/C on the two integration capacitors. Frequencies below the first ordinary FFT band are represented by log-spaced drift terms down to 0.01 Hz bench frequency. Above 8 Hz in model time the initial output noise is stationary. [Noise results](ti_noise.csv) include output noise outside the chosen band, which is excluded from the reported firing jitter. The 200 Hz model cutoff corresponds to 40 kHz on a 200× bench. It is an analysis bandwidth, not a filter in the nominal deck. A physical filter would add its own phase and require retuning. The noise simulations use spectra and a reduced nonlinear solver, not transient random noise inside TI subcircuits.

At 200×, 200 Hz bandwidth gives 6.95 and 6.98 µs RMS opening jitter at 2 and 4 kHz sampling. At 800 Hz bandwidth the corresponding 4 and 8 kHz results are 12.47 and 12.97 µs. At 5,000× they are 54.47 and 55.71 µs for the wider band. These are finite-band estimates. Unfiltered timing jitter, real chopper artifacts and production yield require additional measurements. The same seeds are used across speeds and refinements. Forty-eight trials give only about 10% relative precision for an individual Gaussian standard deviation.

## Reproduce locally

Use the [TI library setup](README.md#scope-and-local-reproduction) and the [C++17 kernel prerequisites](../README.md#reproduce-locally). Run the nominal AC suite and the matched 250 µs cases for 200×, 1,000× and 5,000× first. Then run from this directory.

~~~powershell
$env:OPENBLAS_NUM_THREADS = '1'
python var_spice.py ac noise tran
python propagate.py 48
python budget.py
python schematic.py
python spread_plot.py
python -m unittest test_spread
~~~

[Source contributions](sources_of_error.csv) · [Spread of each opening](event_spread.csv) · [Noise per opening](ti_noise_events.csv) · [TI noise spectra](ti_spectra.csv) · [Budget calculations](budget.py) · [Schematic generator](schematic.py)
