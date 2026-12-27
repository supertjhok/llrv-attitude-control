# Reducing charge-transfer noise at 400 kHz

[Balanced design qualification](qualify/README.md) replaces the three remaining ideal capacitor functions with process MIM devices. It identifies cold transfer and hot settling limits, quantifies mismatch and interstage noise, and tests the separate [ngspice change](qualify/ACCELERATION.md).

[Balanced netlist](mixR.cir) · [Compact netlist](shortR.cir) · [Large-bank netlist](bank6R.cir) · [Previous design](../README.md) · [ngspice review](FORK.md)

**Choose the balanced design when slow noise is the priority.** It reduces differential noise between 1.96 and 19.6 Hz from 87.1 to 41.8 µV RMS. The compact design is a good option under a fixed area budget. Both recover in time for the return sampler. The extra bank capacitance in the third design buys little additional low-frequency improvement.

![Charge-noise spectra, contributions, capacitor plate area and recovery times](tradeoffs.png)

## Circuit results

TT, 27 °C, 1.8 V, 400 kHz, 200× speed. Noise is differential at 0.90 T on one cell. Capacitor area covers both halves of both stages. Each hold measurement uses zero input after a series-source step sets the initial state. Positive drift means the stored amplitude grows.

| Quantity | Previous | Compact | Balanced | Large bank |
|---|---:|---:|---:|---:|
| Case in CSV files | ref | shortR | mixR | bank6R |
| OTA input W/L, µm | 32/1 | 19.2/0.6 | 19.2/0.6 | 32/1 |
| Sampling capacitor, fF | 34.62 | 34.62 | 53.28 | 75.94 |
| Feedback per arm, pF | 69.24 | 69.24 | 106.56 | 151.88 |
| Charge-return setting, ppm | 2.80 | 1.22 | 0.82 | 1.31 |
| 1.96–19.6 Hz, µV RMS | 87.1 | 59.9 | **41.8** | 41.3 |
| 19.6 Hz–196 kHz, µV RMS | 76.8 | 83.2 | 81.9 | 72.5 |
| Whole band, µV RMS | 116.1 | 102.5 | 92.0 | 83.4 |
| Plate area, mm² | 0.177 | 0.169 | **0.241** | 0.327 |
| Drift at 0.2 unit, ppm/update | −0.009 | +0.008 | −0.013 | +0.001 |
| Full-scale drift, ppm/update | −0.147 | −0.024 | −0.029 | −0.038 |
| Time available for recovery, ns | 175 | 375 | 375 | 375 |
| Full-scale recovery to 100 ppm, ns | Missed | 329 | 329 | 329 |
| Packet settling to 1% of one step, ns | 206 | 205 | 217 | 229 |

[All seven designs](designs.csv) · [Spectra](spectra.csv) · [Source contributions](sources.csv) · [Direct holds](holds.csv) · [Timestep and hold checks](sensitivity.csv) · [Settling](settling.csv)

### Why these changes work

* **Find the events.** At 1.96 Hz the original TRACK, CLAMP and packet switches account for 33.2%, 34.1% and 26.2% of output PSD from their white sources. Their sensitivity is concentrated near release of TRACK at 0.033 T, CLAMP at 0.395 T and the two bottom-plate switches at 0.50 T and 0.94 T. [Original timing](events_ref.csv), [compact](events_shortR.csv) and [balanced](events_mixR.csv) give the cumulative phase quantiles. For the balanced design the packet switches are the largest remaining group, at 46.9% of PSD at 1.96 Hz. This fraction grew as other contributions fell.
* **Reduce charge disturbed by switching.** The input pair shrinks at fixed W/L. This reduces the gate area seen through the 56 µm offset capacitor. With a 4 µm sampler and the smaller return tap, shortening the pair brings the low-band result from 83.6 to 59.9 µV. A penalty is increased input-pair flicker contribution above 19.6 Hz, from 32.0 µV in the original to 50.8 µV in the balanced version. The switch widths and 10 pF output loads are unchanged.
* **Increase the charge per unit signal.** For deposited noise charge δQ the state error is δQ/Cf. For a thermalized sampling capacitor the charge variance scales as kT Cs. Increasing Cs and Cf together at fixed ratio therefore reduces that voltage error approximately as 1/√Cs. Contributions from a fixed parasitic charge can fall faster. The balanced cell keeps Cf/Cs = 2,000 and uses 5 µm plates. In the low band TRACK, CLAMP and packet-switch contributions fall from 50.2, 50.9 and 44.6 to 20.8, 20.4 and 28.6 µV RMS respectively. Contributions combine in quadrature.
* **Recalculate the return network.** Both small split capacitors now use 2.5 µm squares. Their equivalent coupling is Ct²/(Cmid + 2 Ct). The [generator](charge400.py) solves for Cmid to give the selected fraction of the actual Cf. This saves area and reduces extra switched capacitance on the sampler. The starting trims were hand-tuned using the [first](initial.csv) and [second](second.csv) sweeps. These are fixed schematic component choices.

The plate estimate counts 2,000 feedback units and one sampler per half, the two return taps, divider shunt and offset MIM by drawn square areas. The 2 pF common-mode and 10 pF output capacitors use an assumed 2 fF/µm². The figure excludes routing, shields, switches, trim logic, spacing and dummies. The feedback array is simulated by its lumped value. The 2.5 µm tap needs layout, matching and parasitic checks.

## Timing and retention

The previous cell read correctly at 0.90 T while the output was still recovering at the **earlier** charge-return sampling edge. In the tighter full-scale test it was 1.60% low at 0.499 T. Moving the end of NULL, CLAMP and isolation earlier by 0.08 T gives release times of 0.290, 0.315 and 0.350 T. Sampling still ends at 0.500 T. A timing-only control changed low-band noise from 87.107 to 87.106 µV, isolating the benefit of device and capacitor changes. It also recovered within 28 ppm before sampling. The [timing sweep](advance.csv) includes the shorter 125 ns advance.

The [settling measurement](probes400.py) uses the final crossing into a ±100 ppm full-scale window about the previous read, from reconnection through 0.499 T. A separate unit-input test measures time from 0.56 T into ±5 ppm full scale of the final read. That is 1% of a 1/2,000 update. The finest maximum step is T/2,000 (1.25 ns). Halving the step from T/1,000 changed the three recovery estimates by less than 1 ns. Coarse T/100 runs overstated settling margin. The revised stages have about 46 ns of recovery margin and at least 620 ns of packet settling margin at TT. A missed deadline is recorded as NaN.

Hold drift is measured over the last 16 updates of 32. The balanced full-scale value is −0.029 ppm/update, −0.027 at T/300, and −0.030 over the last 48 of 96. At 0.2 unit the compact cell has a small positive slope even in the longer test (+0.006 ppm/update). Treat that as a calibration concern. Earlier trials that precharged a cell already near its DC common mode failed periodic closure. The new cells use the converged DC operating point without the original startup pulse. No failed orbit enters the comparison.

The [48-update two-stage checks](chain.csv) give final normalized rate and angle of 0.02399443 and 0.000293873 for the balanced design, versus 0.024 and 0.000294 ideal. Core VDD power is 354 µW. Clock, bias generation and readout power are excluded. These checks use a constant unit drive. No claim of full-maneuver transistor simulation or layout signoff is intended.

## Numerical checks and flight projection

The [time-domain periodic adjoint](../timegrid.py) uses the local ngspice fork's driven PSS operating point, phase-dependent charge and conductance matrices, and individual device noise callbacks. The previous [solver notes](../README.md) describe the source model and normalization. Phase attribution sums the local squared adjoint times white density divided by phase count. Colored components retain cross-phase coherence and are excluded from this event allocation. The source tables include both.

The main comparison uses 5,120 phases and 16 frequency intervals per decade. The [convergence table](convergence.csv) compares like frequency grids. On four intervals per decade, doubling phase count to 10,240 changed low-band RMS by 2.3% for balanced and 2.7% for compact. Coarse trapezoidal integration alone biases this steep low band high by about 7.6%. The 0.5 µV difference between balanced and large-bank low-band noise is too small to rank confidently. The large bank gives the lowest wideband noise in the sweep at 35% more plate area than balanced.

| 100 model seconds, measured gain | Previous | Compact | Balanced | Large bank |
|---|---:|---:|---:|---:|
| RMS attitude error, degrees | 0.00425 | 0.00205 | 0.00215 | 0.00210 |
| RMS opening error, model ms | 2.17 | 2.12 | 2.37 | 2.23 |
| RMS width error, model µs | 183 | 184 | 178 | 164 |

[Model](mission.py) · [Summary](mission.csv) · [504 runs](draws.csv) · [Matched bootstrap](paired.csv)

The model fits even fractional drift at 0.2, 0.6 and 1 unit and uses the bipolar packet gain. Two independent Gaussian sequences follow the measured differential PSD at zero drive, with the rate sample also entering the next angle update. It omits below-band drift, clock jitter, mismatch, signal-dependent noise and the difference between read and interstage apertures. The improved angle error includes the retention change. Quiet controls are reported separately. All runs matched 230 openings. For the balanced design 32 paired draws give a 49% angle-error reduction, with a 95% phase-stratified bootstrap interval of 47–52%. The corresponding opening-time reduction interval spans −36% to +11%. The simulations provide no clear evidence of improved opening times. The intervals describe draw variability only.

## Reproduction

Use `bash local.sh check` in this directory for checks on saved results. Use `bash local.sh run` from the local WSL installation to rerun the study with the parent diagnostic build and PDK. Large intermediate files live in the parent runs directory. Use fresh caches after changing model files or simulator versions in place. The portable netlists use the parent's sky130A link and .spiceinit settings. Nothing requires the cluster or network.
