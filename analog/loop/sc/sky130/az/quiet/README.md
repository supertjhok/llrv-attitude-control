# Lower-noise 400 kHz pitch integrator

[Next iteration](charge/README.md) isolates the switch-opening contributions, compares smaller input devices and larger charge packets, and measures the settling window before acquisition.

[Two-stage circuit](pitch.cir) · [Sampled PNoise deck](noise.cir) · [Original circuit](../README.md) · [Individual device contributions](device.csv) · [Results by source](budget.csv)

**Use the 10 pF version for the next schematic iteration.** The main noise source was the switch connecting the autozero capacitor to the summing node. Widening the transmission gates, enlarging the offset capacitor and adding output capacitance reduced integrated differential noise by 56% in the previous band. Extending the band down to 1.96 Hz gives a smaller 41% reduction. Slow fluctuations still accumulate in the integrator.

![Noise by device group, spectral shape, time-grid convergence, and the hold-error tradeoff](noise.png)

## Circuit selection

All measurements below use 400 kHz, 1.8 V, TT at 27 °C, 2,000 transfers per model second and differential read at 0.90 T. The architecture, feedback bank, 34.62225 fF sampling capacitor and common-mode loop are inherited from [the input-AZ cell](../az.py). A unit is 0.36 V differential. The [configuration](final400.py) selects cap10 from the [load sweep](loads.py).

| Per half of the differential cell | Original | Revised |
|---|---:|---:|
| TRACK, CLAMP and NULL widths, NMOS / PMOS | 0.55 / 1.10 µm | 2.2 / 4.4 µm |
| Offset storage MIM side | 32 µm | 56 µm |
| Offset storage | 2.07 pF | 6.31 pF |
| Total lumped load from each output to ground | 1 pF | 10 pF |
| Nominal charge return per transfer | 2.83 ppm | 2.80 ppm |
| Feedback capacitance | 69.2445 pF | 69.2445 pF |

The three gates use 0.15 µm channels. TRACK is the link from X to Z, CLAMP connects Z to VCM during nulling, and NULL closes local gate feedback. The added output load is an ideal shunt capacitor in the decks. The offset capacitor uses the SKY130 MIM subcircuit. The three gate pairs have four times their original gate area. A first-order 2 fF/µm² plate estimate for the extra 9 pF and the larger offset MIM gives roughly 0.026 mm² of additional plate area across four halves, before spacing, dummies and wiring.

[Candidate results](convergence.csv) · [Short hold tests](short.csv) · [Load sweep](loads.csv) · [Other candidates](extra.csv)

* On the same 1,280-point periodic grid the initial 168.8 µV RMS fell to 132.5 µV with three times wider gates alone. A 44 µm storage capacitor alone gave 163.0 µV and the combination gave 121.7 µV. Doubling input width alone gave 175.1 µV. Device sizing changes both the noise generators and the transfer functions.
* With the final switch and MIM sizes, the 10, 14, 20 and 28 pF loads gave 76.1, 71.3, 66.7 and 63.0 µV. Their 12-cycle full-scale hold losses were 0.146, 0.286, 0.581 and 1.426 ppm per clock. I chose 10 pF to retain most of the broadband improvement while keeping the full-scale loss near the original 0.107 ppm. This is a finite design sweep. The 28 pF choice minimizes noise in that sweep and loses more state.
* The doubled-input-width variants also showed roughly −3 ppm per clock at the initial trim. One such variant, area, failed orbit verification and has no reported periodic noise result.

## Source attribution

[Grouped spectra](spectrum.csv) · [Per-device variance](device.csv) · [Grouping code](budget.py)

The table uses 5,120 phases, 16 frequency intervals per decade and 19.6 Hz to 196 kHz. The RMS entries add in quadrature. Percentages refer to variance. The input pair's other terms include channel thermal noise and the remaining BSIM terms. The underlying CSV retains the separate mechanisms.

| Generator | Original µV RMS | Revised µV RMS | Original share | Revised share |
|---|---:|---:|---:|---:|
| TRACK | 121.9 | 32.2 | 48.9% | 17.6% |
| CLAMP | 55.1 | 29.4 | 10.0% | 14.6% |
| Input pair, other | 86.4 | 42.8 | 24.6% | 31.1% |
| Input pair, flicker | 39.8 | 32.0 | 5.2% | 17.3% |
| PMOS current sources | 50.7 | 25.1 | 8.5% | 10.7% |
| NULL | 20.8 | 16.3 | 1.4% | 4.5% |
| All generators | **174.3** | **76.8** | 100% | 100% |

At 1.96 Hz in the revised cell, TRACK, CLAMP and the packet switches contribute about 33%, 34% and 26% of PSD respectively. Integrating from 1.96 Hz raises the totals to 196.3 and 116.1 µV. This is why simply increasing the amplifier load gives little further benefit at slow offsets. The near 1/f² shape is consistent with accumulated charge noise. The input pair dominates the revised budget in the original band, while the switches dominate the slow end.

## Improving convergence

The local [diagnostic build](build.sh) uses an archive of the unmodified fork at b077f4ff69a71b772476c69969a4d4ff89f92290. [Instrumentation](instrument.py) runs only in the temporary source tree. It reports the individual powers already summed by PNoise, enables the fork's separable evaluator for supported noise laws and exports the retained linearization. The previous uninstrumented 53-sideband spectrum is reproduced at every offset. The native 53-sideband solve gives **120.72 and 69.41 µV**. Those values miss folded energy, especially in the original cell.

The independent [time-grid solver](timegrid.py) uses the same ngspice PSS orbit, device Jacobians and BSIM noise callbacks. It avoids the large harmonic conversion matrix. Python solves the periodic adjoint separately from the built-in ngspice harmonic solver. The native sparse limits remain unchanged. Relevant fork code includes [Jacobian sampling](https://github.com/mandalsoumyajit/ngspice/blob/b077f4ff69a71b772476c69969a4d4ff89f92290/src/spicelib/analysis/dcpss.c#L445-L465), [device power accumulation](https://github.com/mandalsoumyajit/ngspice/blob/b077f4ff69a71b772476c69969a4d4ff89f92290/src/spicelib/analysis/dcpss.c#L1525-L1610) and [noise laws](https://github.com/mandalsoumyajit/ngspice/blob/b077f4ff69a71b772476c69969a4d4ff89f92290/src/spicelib/analysis/dcpss.c#L7359-L7405).

1. At zero differential input, run driven PSS and require a retained orbit with normalized closure residual at most one. The startup pulse precharges the common-mode sensor and ends before settling. The 5,120-point residuals were 0.035 and 0.704. There are 285 circuit unknowns.
2. At each phase export G and C for G x + d(C x)/dt = i. Use [five complex test loads](fold.py) to identify the unordered terminal pair of each independent current generator. Check the signature at every phase, exclude redundant device totals and require supported separable laws. The baseline has 464 active generators. The method is specific to fixed-pair sources. Arbitrary correlated gate and channel noise would need a covariance model.
3. With h = T/P, solve the transpose of the second-order backward difference (BDF2) charge equation. The backward step uses (G + 1.5 C/h)ᵀ aₛ = Cᵀ(2 aₛ₊₁ − 0.5 aₛ₊₂)/h + P dₛ, where d is the differential observation at the read sample. Close both future states with the phase factor exp(−j2πfT). Use the corresponding first-order equation for the backward Euler check.
4. Rotate the adjoint by exp(+j2πft), multiply each terminal difference by its instantaneous noise amplitude, and average squared magnitude for white noise. For flicker noise use the normalized inverse FFT and weight each origin by |f + q fclk| raised to the negative model exponent. The [regressions](test_quiet.py) compare against an explicit forward solve at every positive and negative origin of a time-varying RC circuit, and against the fork's per-source harmonic contributions. PSD normalization and frequency direction are tested independently.

| Phase points, four intervals per decade | Original µV | Revised µV |
|---|---:|---:|
| 1,280 | 168.76 | 76.05 |
| 2,560 | 172.93 | 77.09 |
| 5,000, switch centers aligned | 174.70 | 77.61 |
| 5,120 | 174.73 | 77.64 |
| 10,240 | 175.53 | 77.91 |

The last doubling changes RMS by 0.45% and 0.35%. Changing to backward Euler at 5,120 points gives 172.01 and 76.45 µV. Refining the frequency integral from four to sixteen intervals per decade gives 174.33 and 76.79 µV with BDF2. The published comparison uses that finer integral. These differences characterize numerical sensitivity. They do not bound model error or establish accuracy below the simulated band.

[Transient device-noise samples](transient.csv) · [Test driver](tn.py)

The native transient-noise cross-check used two seeds, eight discarded cycles and 32 samples per record, with maximum step 1/(6 bandwidth). Pooling within-record variance at 41.6 MHz gives 145.0 versus 70.3 µV. At 102.4 MHz it gives 166.4 versus 69.0 µV. These short records confirm the direction of change. Their flicker floor is 12.5 kHz and they cannot verify the low offsets.

## Signal integrity and the pitch loop

[Final cell holds](holds.csv) · [Direct cascade](chain.csv) · [Pitch summary](pitch_summary.csv) · [Individual runs](pitch_runs.csv) · [Paired uncertainty](paired.csv)

The revised 32-cycle holds at 0.2, 0.6 and 1 unit gave −0.009, −0.053 and −0.147 ppm per update, with −0.014, −0.052 and −0.148 under tighter settings. The measurement uses the final 16 changes. The two intermediate holds provide independent checks. A 1 mV OTA offset changes equivalent normalized drive by −6.84 ppm. The bipolar packet gain is 0.999767. A sparse startup trial failed at the reset source. The accepted transient comparison keeps KLU and tightens relative tolerance from 2e−5 to 8e−6, absolute current and voltage tolerances from 10 pA and 1 µV to 2 pA and 0.2 µV, and maximum step from T/100 to T/300.

After 48 direct unit-input updates the cascade gave 0.02399448 rate and 0.000293909 angle versus 0.024 and 0.000294 ideal. The two 1.8 V cores drew 354.7 µW together, about 887 pJ per update, essentially unchanged. This excludes the larger clock-driver load, reference generation and external readout. Total chip power and layout area remain open.

The [100-second pitch projection](system400.py) uses the earlier sampled pilot, fitted retention and independent colored noise records for the two stages, with the measured rate noise also entering the next angle update. The 1.96 Hz floor corresponds to one cycle in the 102 model seconds including guard time. Below-band power is omitted. Both designs use their own zero-state spectrum along the full maneuver. The model approximates the interstage sample by the 0.90 T read and omits cross-stage device correlations, mismatch, jitter and variation with signal. These are conditional predictions.

| Measured packet gain, 1.96 Hz to 196 kHz | Original | Revised |
|---|---:|---:|
| RMS opening error, model ms | 3.380 | 2.172 |
| RMS opening error, hardware µs | 16.90 | 10.86 |
| RMS pulse-width error, model µs | 301.3 | 182.5 |
| RMS angle error, degrees | 0.00451 | 0.00425 |

The 32 paired draws span eight phase alignments. All 224 simulations including the quiet and calibrated controls matched 230 openings. A phase-stratified paired bootstrap gives 36% less opening error (95% interval 15–52%) and 5.7% less angle error (1.4–10.0%). These intervals describe simulation sampling only. With exact gain calibration the corresponding opening errors are 3.121 and 2.111 ms. In quiet calibrated operation the original has lower opening error, 7.3 versus 39.6 model µs.

**Next design priority.** Measure the joint rate and angle noise at the interstage aperture, then reduce charge disturbed by TRACK and CLAMP. The present improvement mostly lowers the broadband floor. Verify switch parasitics, PVT, clock loading and the physical 10 pF capacitor before committing to layout.

## Local reproduction

In this directory under WSL, use `bash build.sh` to build the diagnostic binary from the pinned local checkout and `bash local.sh run` for the experiments. The scripts expect the parent project's SKY130A environment, SciPy, NumPy, Matplotlib and local C/C++ toolchain. No network or cluster is required. Use a fresh runs directory after changing the circuit, code or PDK. The native portable decks use the parent's .spiceinit settings, a local sky130A link and a separate working directory per deck. Run `bash local.sh check` for regression tests. Two cross-checks require the binary caches generated by the experiments. The CSVs and chart are retained separately.
