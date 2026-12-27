# Balanced 400 kHz integrator with SKY130 MIM capacitors

[Revision 2](rev2/README.md) addresses the cold transfer and hot recovery failures below and tests per-stage correction.

[Two-stage transient circuit](balanced_mim.cir) · [Two-stage PNoise circuit](joint.cir) · [Previous design](../README.md) · [Separate ngspice acceleration](ACCELERATION.md)

**The nominal design works at 400 kHz. The full corner envelope needs another circuit revision.** At TT, 1.8 V and 27 °C the measured full-scale recovery time is 329 ns within 375 ns, with a gain error of −232 ppm and fitted retention drift of −0.026 ppm/update. Cold charge transfer, hot settling and capacitance across the return divider are the first layout and circuit risks. The worst supply/temperature combinations here are engineering stress tests, with no assumption of a production operating range.

![Voltage recovery, gain mismatch, output noise and interstage coherence](qualification.png)

## Process devices and experiment

The [generator](devices.py) retains the matched 5 µm unit, sampler, offset and return capacitors and replaces the equivalent feedback bank, common-mode averaging and output capacitors with `sky130_fd_pr__cap_mim_m3_1`. All 32 functional capacitor instances in the two-stage deck use the PDK. Explicit wire and coupling estimates remain ideal. No physical extraction was available. The library is Ciel SKY130A revision `a492ff787163f93ce9ebc382b23c58c0de33afa3`, file `libs.ref/sky130_fd_pr/spice/sky130_fd_pr__cap_mim_m3_1.model.spice`, lines 16–29. Corner definitions come from `libs.tech/ngspice/sky130.lib.spice`, including TT at lines 18–28 and TT mismatch at lines 343–353.

* The model includes process-dependent dimension bias, area and perimeter capacitance, metal and via resistance and local Gaussian capacitance mismatch. Each feedback arm uses one grouped instance with `m=2000 mf=2000`. The multiplier scales parallel capacitance and conductance. The finger count scales the standard deviation of the mean by 1/√2000. The local [device probe](models.py) read 53.28225 fF and 106.5645 pF directly from ngspice and confirmed both capacitor and resistor multipliers. It also reproduced identical draws on repeating seed 2. The PDK prints a hierarchy multiplier warning. There is no additional enclosing multiplicity.
* Typical 2 and 10 pF loads use the inverse PDK nominal formula (about 31.46 and 70.55 µm squares). These are electrical sizes. Tiling, matching, physical rules, gradients, routing, shields and substrate coupling remain to be checked. Grouping neglects distributed array RC and spatial variation.
* [Single-cell screen](screen.py) applies positive and negative input packets, then opposite series-source steps at zero input in the same 32-clock run. Gain comes from half the difference of the two mean packet increments, normalized to 1/2000. The fit Δx = a x + b over the two holds separates amplitude drift from additive offset. Positive a means growth. Read at 0.90 T, differential full scale 0.36 V. Recovery is the last entry within ±100 ppm FS of the prior read before 0.499 T. Packet settling measures ±5 ppm FS around the final read after 0.56 T. A settling NaN means a missed window. Failed simulations have a separate status and blank results. The short fit cannot establish long-term stability.
* The [PVT sweep](pvt.csv) uses TT, SS, FF, SF and FS, 1.62/1.80/1.98 V and −40/27/125 °C. Clock rails and common-mode reference follow the supply. The 20 µA reference and 1.12/0.42 V cascode biases stay fixed. The first 45 cases use typical passives. Four separate RC corners use nominal MOS, voltage and temperature. These screens are independent of the nominal mismatch ensemble and coupled noise experiment.

## What fails and what to change

| Condition | Observed result | Design implication |
|---|---|---|
| All 15 nominal-wiring cases at 125 °C | 138–623 ppm pre-sample error at T/500 | Increase recovery time or drive strength |
| SS, 1.62 V, −40 °C | −37.24% gain error, 303 ppm pre-sample error at T/1000 | Characterize switch conductance near midrail and bias headroom before trim |
| Nominal TT with 1 pF summing-node and 2 pF output wiring per arm | 289 ppm pre-sample error | Bound interconnect and output capacitance |
| Nominal TT with 0.1 fF directly between tap and bottom plate per arm | +0.912 ppm/update drift | Shield the divider and provide return trim |
| Nominal TT with 25 fF per sampler plate instead of 5 fF | −0.070 ppm/update drift | Include switch and routing parasitics in trim characterization |
| Nominal TT with 30 Ω feedback routing instead of 5 Ω | −0.026 ppm/update drift | Relatively insensitive within this range |

**16 of 45** miss the recovery criterion. At the worst cold point the [plate probe](aperture.csv) finds just 311 mV across the sampling capacitor at 0.499 T for 360 mV applied, including 44.5 mV differential remaining on the bottom plates. Another 48.4 mV remains across the capacitor at 0.939 T. This confirms incomplete charge exchange and explains part of the error. Earlier amplifier reconnection alone leaves a 37.6% gain loss. A cold switch and bias redesign takes priority over static gain trim.

[Parasitic sweep](parasitics.csv) · [Refinement and retries](refine.csv) · [Earlier timing](advance.csv) · [Combined stress](stacked.csv) · [Solver cross-checks](retry.csv)

Advancing the NULL, CLAMP and TRACK release sequence by a further 100 ns gives 475 ns for recovery. The worst nominal-wiring hot error falls to 73 ppm at T/500 and 75 ppm on refinement. At FS, 1.98 V and 125 °C with combined load it rises to 598 ppm. Another 100 ns brings this to 123 ppm while worsening drift from about −9.5 to −30 ppm/update. This shortens the autozero interval. Retain the original schematic as the baseline and evaluate stronger, adjustable drive and a smaller output bus. The combined case includes all wire stresses listed above plus 2/1.8 fF differential-side coupling to TRACK. The latter alone had little impact. The 0.1 fF bridge adds about 0.94 ppm of Cf, enough to exceed the nominal 0.82 ppm return setting.

The primary transient runs use Gear 2, maximum step T/500 or T/1000 and relative tolerance 8 × 10⁻⁶. The LH passive case and bus-loaded runs had timestep failures. Retrying at 2 × 10⁻⁵ with looser absolute tolerances at T/501 and/or T/1001 recovered these cases. For the remaining stacked hot FS failures, separate sparse-solver and relaxed charge-tolerance runs agree to within 0.1 ppm FS on pre-sample error. Failed rows are preserved. Treat small sub-0.03 ppm/update retention differences cautiously given the numerical spread.

## Mismatch and calibration

[64 die draws](mismatch.csv) · [Sample statistics](spread.csv)

All 64 TT mismatch runs at 1.8 V and 27 °C completed, with seeds 301–364 set before deck loading. The process `tt_mm` section enables both device and MIM mismatch. All 64 recovered within 100 ppm, taking 316–351 ns. These samples do not constitute a yield estimate.

| Metric | Mean | Sample standard deviation | Range |
|---|---:|---:|---:|
| Packet gain error | −0.058% | 0.389% | −0.914 to +0.826% |
| Hold offset per update | +0.069 µV | 0.408 µV | −0.896 to +1.281 µV |
| Amplitude drift per update | −0.022 ppm | 0.025 ppm | −0.075 to +0.020 ppm |
| One feedback arm | 106.563 pF | 0.0137 pF | 106.526 to 106.596 pF |

The gain error correlates at r = 0.99975 with the mean of the two sampling capacitances. The process expression predicts 0.028/(4.975√2) ≈ 0.398% relative spread of their mean, consistent with the simulation. Use bipolar per-stage gain calibration and a separate zero-input offset measurement. A constant 0.408 µV/update alone would accumulate to 81.6 mV in 200,000 updates if uncorrected and linear. This extrapolation motivates offset calibration.

## Coupled noise

[Joint adjoint](joint.py) · [Complex spectra](joint5120.csv) · [Coherence](coherence.csv) · [Band integrals](bands.csv) · [Integration and residual model](statistics400.py)

The two real transistor stages run together with a half-cycle clock shift and zero input. The [diagnostic build](../../README.md) supplies driven PSS matrices and noise generators. The analysis uses one coupled 586-unknown orbit and 952 active generators. Three adjoints observe the rate read at 0.90 T, the rate voltage at the angle stage's bottom-plate release at 1.00 T and the angle read at 1.40 T. The aperture voltage is a point observation. The angle output includes the actual time-varying switch network over the entire transfer.

For each frequency the code aligns next-period samples by exp(+j2πfT), sums shared complex source products Hᵢ Hⱼ* and retains flicker coherence across phases. Source groups are assigned by physical stage. The two-stage network includes reverse loading. The model uses ideal shared voltage sources and clocks, so external supply, clock, reference and substrate noise are absent. The PSS solution is nominal and linearized about zero drive.

| Differential RMS | 1.96–19.6 Hz | 19.6 Hz–196 kHz | Whole band |
|---|---:|---:|---:|
| Rate read | 41.6 µV | 81.8 µV | 91.8 µV |
| Rate at angle sampling edge | 41.6 µV | 82.3 µV | 92.2 µV |
| Angle output | 413.6 µV | 82.9 µV | 421.8 µV |
| Angle from rate-stage sources | 411.5 µV | 13.1 µV | 411.7 µV |
| Angle from angle-stage sources | 41.6 µV | 81.9 µV | 91.9 µV |

The rate stage contributes 99.0% of low-band angle variance and 95.3% across this band. At 1.96 Hz squared coherence is 0.996 and angle lags rate by 89.99°. The whole-band same-index correlation of 0.00011 reflects that quadrature relationship. A scalar correlation coefficient misses it. Noise flowing back from the angle stage contributes only 1.45 µV RMS to the rate read.

Rate read versus rate at the sampling edge has correlation 0.99983 in the low band and 0.503 above it. Using the measured gain and retention in a discrete integrator to subtract the propagated rate leaves 91.95 µV RMS angle residual using the read and 91.87 µV using the aperture. The prior approximation of propagating one rate sequence plus independent local noise is useful at this operating point. Preserve the frequency-dependent cross-spectrum for timing studies. No new flight accuracy estimate is inferred.

The phase count sweep uses [1,280](joint1280.csv), [2,560](joint2560.csv) and [5,120](joint5120.csv) samples. The two finer grids use eight intervals per decade, with Simpson integration in log frequency. The last doubling changes low-band rate and angle RMS by 3.7% and 3.7%, and whole-band rate by 1.0%. The 5,120-point PSS normalized residual was 0.666 below the acceptance limit of 1. The adjoint closure residual was 1.34 × 10⁻¹¹. The [independent forward test](test_qualify.py) verifies the complex phases and normalization on a coupled time-varying linear circuit. These checks establish the trend while leaving several percent uncertainty in the low-band numbers. All metrics depend on the stated lower cutoff.

## Reproduction

Use WSL and the [parent prerequisites](../../README.md). Run `bash local.sh check` for saved results or `bash local.sh run` for the full circuit study. Use fresh parent orbit caches after changing the simulator or PDK. The portable decks need the parent sky130A link and .spiceinit in a dedicated working directory. The [separate simulator tests](ACCELERATION.md) use a second executable. All runs are local.
