# Keeping the LLRV integrator state through autozero

**400 kHz follow-up** · [Device noise budget, revised circuit and periodic convergence](quiet/README.md). This study revisits the sideband and low-frequency limits below.

[400 kHz cascade](pitch_200.cir) · [1 MHz cascade](pitch_500.cir) · [400 kHz sampled PNoise](noise_200.cir) · [1 MHz sampled PNoise](noise_500.cir) · [Previous SKY130 circuit](../README.md)

**The charge-return network works. The main remaining question is noise bandwidth.** At 400 kHz it reduced drift at full scale from −2.79 to −0.107 ppm per transfer. The new circuit slightly improved projected firing times in the measured band at that clock. The earlier output-CDS design still gave lower trajectory error. At 1 MHz, even the ordering of the firing errors depends on the transient settings.

![Charge storage, measured drift, sampled spectra and predicted firing timing](results.png)

## Where the state lives

The same fully differential cascode OTA and continuous common-mode loop run at 1.8 V. The two halves below are mirror images. Each half uses the following connections.

~~~text
                  69.2445 pF          5 ohm
          X o─────────||────────────/\/\/─────────o OUT
            |                                       |
            +── TRACK ── Z ───||─── gate ── NULL ───+
            |            |   2.07 pF
            |          CLAMP
            |            |
            |           VCM
           SUM
            |
VCM ─ REF ─ B ───||──── P ─── ACQUIRE ── input
            |    Cs     |
            |         RETURN ── VCM
            |
            +────||──── M ──||── A ── ACQUIRE ── OUT
                 Cs     |   Cs   |
                       Cmid    RETURN ── VCM
                        |
                       VCM
~~~

[Generator](az.py) · [OTA](../chip.py) · [Clock detail](cycle.csv)

The feedback capacitor stays connected to X and OUT through every null. The reset path across it opens once at startup. When TRACK opens, X floats and moves with OUT. The voltage across the feedback bank carries the state even as the raw output falls almost to zero. The autozero capacitor stores the amplifier correction at the input gate. Non-destructive here describes the switching topology. Finite gain, parasitics and leakage still disturb the charge.

* At 0.033 T isolate the offset capacitor from X. Clamp Z to 0.9 V at 0.058 T. Close gate-to-output feedback at 0.078 T. Release NULL, CLAMP and then reconnect TRACK at 0.370, 0.395 and 0.430 T. At 1 MHz the three release events are 0.018 T later to give nulling longer to settle.
* Reference B from 0.17 to 0.50 T. Acquire the input and previous output from 0.21 to 0.512 T. Transfer B to X from 0.54 to 0.94 T and return P and A to VCM from 0.56 to 0.96 T. Read at 0.90 T. Mask the raw output during nulling.
* The second stage lags by half a cycle. It samples the rate near phase 1.00, before the next isolation. The [cascade](chain.py) drives the second stage directly. It removes the previous ideal interstage subtraction and gain buffer.

The SKY130 unit MIM is Cs = 34.62225 fF. The split capacitors transfer an effective capacitance Cs²/(Cmid + 2 Cs) from the previous output to B. Dividing by Cf gives the nominal fraction returned each clock. The 400 kHz and 1 MHz test decks use 6.048 and 5.625 pF at M, equivalent to 0.196 and 0.211 fF coupling or 2.83 and 3.04 ppm. The trim is physical in the netlist. These are two fixed component selections. A selectable array, extraction of the floating midpoint and a calibration controller remain design work.

## Direct simulation

[Matched holds and independent states](validation.csv) · [Final setting](tuned.csv) · [Initial sweep](cells.csv) · [48-cycle cascade](chain.csv)

TT at 27 °C. Each hold uses a series voltage step to establish the initial differential state, then zero input. Reported drift is the average fractional change over the last 16 of 32 updates. The series source is constant after initialization. One normalized unit is 360 mV differential.

| Initial state | 400 kHz without return | With return | 1 MHz without return | With return |
|---|---:|---:|---:|---:|
| 0.2 | −2.691 | −0.005 | −2.894 | +0.078 |
| 0.6 | −2.721 | −0.036 | −2.949 | −0.079 |
| 1.0 | −2.789 | −0.107 | −3.057 | −0.237 |

All entries are ppm per clock. **The small positive drift at 1 MHz is uncertain.** Changing from KLU at relative tolerance 2e−5 and max step T/100 to sparse at 8e−6 and T/300 changes +0.078 to −0.061. At full scale the refined values are −0.108 and −0.264. The three-state fit predicts the two independent 0.4 and 0.8 holds within 0.001 ppm at 400 kHz and 0.070 ppm at 1 MHz. The full 100 model seconds require 200,000 clocks. Even a constant 0.1 ppm per cycle changes a held state by about 2% in that interval.

The slow 100 MΩ and 2 pF averaging branches make initialization significant. For the main input-AZ runs a 40 fC startup pulse precharges the common-mode sensor after transient operating-point fallback. The sparse and untrimmed controls start close to 0.9 V directly and omit the pulse. Check the measured common mode in the CSVs. Earlier 128-cycle probes captured continuing common-mode drift. A 1 MHz uncompensated long run failed the timestep test and was replaced by a complete 32-cycle run. The comparison above uses the same duration throughout.

| Measurement | 400 kHz, 200× | 1 MHz, 500× |
|---|---:|---:|
| Bipolar packet gain, ideal 1 | 0.999709 | 0.999645 |
| Change in equivalent input for 1 mV offset, ppm of unit drive | −7.50 | −9.80 |
| Final rate, ideal 0.024 | 0.02399305 | 0.02399161 |
| Final angle, ideal 0.000294 | 0.000293877 | 0.000293797 |
| Two-stage VDD power | 354.7 µW | 354.7 µW |
| Energy per two-stage update | 887 pJ | 355 pJ |

Compared with the [earlier uncorrected offset probe](../probes.csv) at about −3,372 ppm, the offset response falls by about 450× and 344×. The 48-step paired runs use a constant unit input. After timestep failures the 1 MHz pair used 1e−11 A and 1e−6 V absolute tolerances. The core power excludes reference and clock generation, drivers, readout and the pilot. The feedback banks use the previous verified lumped MIM equivalent. Switches, OTA and smaller MIM capacitors use SKY130 models. This is schematic simulation. Earlier trim settings at the slow process corner lost 8 and 56 ppm per update at full scale. The TT trims have no yield or corner guarantee.

## Periodically switched noise

[Matched comparison](noise.csv) · [Final trim](refined.csv) · [Phase and sideband sweep](spot.csv) · [Higher order check](limit.csv) · [Transient reference](transient.csv) · [Bandwidth check](wide.csv)

The local ngspice fork at b077f4ff69a71b772476c69969a4d4ff89f92290 ran driven PSS followed by cyclostationary sampled PNoise on the entire switching cell at zero differential input. Each frequency uses one complex differential event at phase 0.90. This retains the correlation between the two arms. For the prior rate cell the event measures the CDS receiving plates. For the new cell it measures the OTA outputs. No extra kT/C term was added.

Startup finishes before the eight-period settling interval ends. The [noise driver](periodic.py) uses relative tolerance 2e−5, absolute tolerances 10 pA and 1 µV and steady coefficient 2. The [sweep](sweep_noise.py) checks orbit retention, sideband count, cyclostationary mode, KLU, convergence and the vectors. Final normalized closure residuals were 0.261 and 0.078 on 1,024 phase points with 285 unknowns and 1,838 states. See the fork's [event definition](https://github.com/mandalsoumyajit/ngspice/blob/b077f4ff69a71b772476c69969a4d4ff89f92290/docs/rf/PSS-STABILITY.md#L610-L654), [KLU constraints](https://github.com/mandalsoumyajit/ngspice/blob/b077f4ff69a71b772476c69969a4d4ff89f92290/docs/rf/PSS-STABILITY.md#L859-L880) and [closure criterion](https://github.com/mandalsoumyajit/ngspice/blob/b077f4ff69a71b772476c69969a4d4ff89f92290/docs/rf/PSS-STABILITY.md#L968-L989) in the local sibling checkout.

| Differential RMS at the sampled nodes | 400 kHz | 1 MHz |
|---|---:|---:|
| Previous output CDS, 512 phases, 53 sidebands | 136.4 µV | 157.0 µV |
| Input AZ, initial trim, 512 phases, 53 sidebands | 119.0 µV | 155.0 µV |
| Input AZ, final trim, 1,024 phases, 33 sidebands | 102.2 µV | 132.3 µV |
| Input AZ, final trim, 1,024 phases, 53 sidebands | 120.7 µV | 155.1 µV |

These are **band-limited estimates**. The one-sided PSD integral covers 0.000049 to 0.49 times the clock, or 19.6 Hz to 196 kHz and 49 Hz to 490 kHz. The grid has four intervals per decade. Integrating the exported V²/Hz samples in linear frequency reproduces the fork's RMS. Compare within a clock column since the absolute bandwidth differs.

**Sideband convergence remains open.** At 0.1 times the clock, doubling 1,024 phase points to 2,048 on the initial trim changes the 53-sideband PSD by about 2.3% and 0.2%. Increasing the final trim from 53 to 59 sidebands raises the same PSD by 13.3% and 8.6%. The latter matrix uses 3,841,431 of the fork's four million allowed sparse entries. Sharp switching edges extend beyond those harmonics. At one offset the sample RMS vector starts at zero by definition. Use the PSD column for spot checks.

The [transient noise check](transient.py) uses native device noise with linear interpolation and analytical flicker, eight warm-up cycles, 32 samples per record and a maximum step of 1/(6 bandwidth). Pooling the two final-trim records by variance, raising source bandwidth from 26 to 104 times the clock takes the sample standard deviation from 94 to 145 µV at 400 kHz and 124 to 155 µV at 1 MHz. These records miss slow fluctuations, use a flicker floor of one clock divided by 32 and have considerable sampling uncertainty. They independently show bandwidth sensitivity. They do not establish a broadband noise floor.

## Consequences for the 100-second pitch maneuver

[Projection](pitch.py) · [Summary](summary.csv) · [496 phase and noise runs](ensemble.csv)

The solver fits fractional drift as a + b x² + c x⁴, applies it once per transfer and reconstructs a ramp from each 0.90 T read. The previous design uses its own earlier retention fits. Both stages get independent Gaussian sample sequences with the measured rate-cell spectral shape. Real white draws are filtered by √(PSD × clock/2) after conversion to normalized units. The one-sided PSD is linearly interpolated and zero outside the measured band. The previous readout includes its 1.01129 gain. The rate noise also enters the next angle increment once. This approximates the downstream aperture by the rate read and assumes stationary zero-state noise along the maneuver. It omits cross-stage device correlations, clock jitter, sub-band drift and signal dependence. The earlier idealized sample-noise model is disabled.

| RMS opening error in model ms | 400 kHz | 1 MHz |
|---|---:|---:|
| Input AZ without charge return, quiet | 29.246 | 31.241 |
| Input AZ with charge return and measured packet gain, quiet | 0.591 | 0.353 |
| Input AZ with charge return and calibrated gain, quiet | 0.007 | 1.066 |
| Previous CDS with calibrated gain and 53-sideband noise | 3.471 | 3.926 |
| Input AZ with calibrated gain and 53-sideband noise | 3.112 | 4.129 |
| Same, refined transient retention fit | 3.073 | 3.725 |

Each quiet row pools eight phase alignments. Each noisy row uses 32 matched random draws across the eight phases. Every run matched all 230 reference openings. Divide model time errors by 200 or 500 for hardware time. The noisy input-AZ angle errors were 0.00388° and 0.00704° RMS versus 0.00318° and 0.00362° for output CDS. Gain calibration assumes exact unit packet gain. The exceptionally small 400 kHz quiet opening error results from cancellation and does not imply equally accurate angle or a timing guarantee.

**Next experiment.** Keep the 400 kHz design for further development. Resolve the 1 MHz settling dependence, obtain longer transient noise records with increasing source bandwidth and measure the joint rate and angle spectra at the actual interstage aperture. Include extracted midpoint parasitics before selecting a trim array.

## Reproduce locally

From the parent sky130 directory run `bash local.sh az` for all experiments and figures or `bash local.sh az-check` for regression checks. The [script](../local.sh) uses the local fork, PDK and toolchain described in the parent report. No cluster or network access is needed. Each portable deck expects a sky130A link and the same .spiceinit settings as [the runner](periodic.py). Keep each deck in its own directory because each writes trace.dat. Reruns use cached transients in ../runs and periodic decks and logs in runs. Start with fresh cache directories if the models or binary change in place.
