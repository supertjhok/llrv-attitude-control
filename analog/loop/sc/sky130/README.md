# A SKY130 differential pitch computer

**Follow-up experiment** · [Input autozero, charge return and sampled PNoise](az/README.md) tests the retention and noise assumptions below using the local ngspice fork.

[400 kHz deck](pitch_200.cir) · [1 MHz deck](pitch_500.cir) · [All-MIM check at 400 kHz](mim_200.cir) · [All-MIM check at 1 MHz](mim_500.cir) · [Previous design](../gen2/README.md)

**The integrated core works, but I would keep the second-generation design for timing accuracy.** The two-stage SKY130 model draws about 355 µW from its 1.8 V rail. Sampling the amplifier offset suppresses the per-cycle effect of a 1 mV input error by about 84×. The penalty is disturbing the feedback capacitor on every update. The resulting retention error depends on the stored voltage. A good short step response alone does not establish accuracy over 200,000 transfers.

![Single arm of the differential integrator and nonoverlapping switch timing](circuit.png)

## What was built

The [OTA](chip.py) uses a differential NMOS input pair, NMOS and PMOS cascodes and two high-impedance outputs sharing a tail current. Each output feeds a matched 100 MΩ and 2 pF parallel sensing branch. Two matched sensor pairs compare their midpoint with 0.9 V. Their summed currents drive a diode-connected PMOS and the two PMOS source gates. The common-mode loop therefore moves both outputs together. No ideal differential amplifier is used inside the integration loop.

The [cell](cell.py) uses complementary SKY130 1.8 V transmission gates and opposite signal polarities. The rate and attitude cells run half a clock apart. The [cascade](pair.py) uses ±0.18 V per normalized unit about 0.9 V. One unit of angle is 0.1 rad. With N = 2,000 updates per model second, each cell ideally adds its input divided by 2,000 per cycle. Scaling the clock from 400 kHz to 1 MHz changes speed from 200× to 500×.

**This is a transistor-level schematic study.** The reference current, cascode bias voltages, complementary clock drivers, common-mode averaging passives, 1 pF output loads, source and high-impedance interstage subtraction/buffer are idealized. The buffer gain is 1.01129. The pilot, valve and continuous readout reconstruction are outside the integrated netlists. There is no layout, extracted interconnect or package model. The power figures exclude the input and clock sources, external bias generation, ideal buffers and downstream electronics.

### Reset, signal sampling and subtraction

- At 0.12 T the output plate of the feedback capacitor is isolated. At 0.17 T local feedback closes around the amplifier. The input samples from 0.21 T, with the reference captured before the signal gate opens.
- From 0.29 T to 0.47 T each output coupling capacitor is clamped to VCM on its receiving plate. It stores the reset level, including amplifier offset. Local feedback opens at 0.50 T and the input disconnects at 0.512 T.
- At 0.54 T the feedback bank reconnects. Returning the input plate to VCM at 0.56 T transfers the packet. The floating receiving plate now presents the change from reset to signal. Read at 0.90 T. The raw output collapses during autozero and must be masked from the continuous pilot.
- Each feedback gate has an oppositely clocked dummy with drain and source tied to the storage plate. The rate and angle feedback NMOS widths are 1.03 and 1.05 µm. The dummy is 0.42 µm. PMOS widths are twice those values. These simulation choices target different operating amplitudes. They need physical trim and mismatch checks.

### Capacitors and area

The local [AC check](caps.csv) of the SKY130 M3 MIM model gave 34.62225 fF for a 4 µm square and 982.50225 fF for the 22 µm square used for subtraction. The 2,000-unit bank measured 69.2445 pF, with about 57 µΩ model series resistance. Long transients use that lumped capacitance with 5 Ω of assumed routing resistance. The sampling and subtraction capacitors retain their full PDK subcircuits. The [seven-cycle checks](full_mim.csv) also use an area-equivalent PDK MIM instance in each feedback path. The all-MIM and lumped versions differed by about 13 and 29 ppm of final rate at 200× and 500× respectively. The tiny angle after seven steps is less well resolved. Do not infer sub-ppm absolute accuracy from the fit.

Four feedback banks require 8,000 unit plates or **0.128 mm²** of nominal plate area before spacing, dummies, shielding, routing, switches and amplifiers. A single equivalent square used for simulation is not a layout proposal.

## Circuit measurements

![Waveforms, common-mode recovery, stored-state drift and firing-time comparison](performance.png)

[DC gain](dc.csv) · [Common-mode injection](common_mode.csv) · [134 cell tests](probes.csv) · [Two-stage tests](pair.csv) · [256-cycle traces](extended.csv) · [Hold tests](steady.csv) · [Clock detail](waveform.csv)

| Direct ngspice measurement | 400 kHz | 1 MHz |
|---|---:|---:|
| Mean VDD power, two stages | 354.8 µW | 354.9 µW |
| Energy per two-stage update | 887 pJ | 355 pJ |
| Rate after 256 updates, ideal 0.128 | 0.12800191 | 0.12800169 |
| Angle after 256 updates, ideal 0.008224 | 0.00822487 | 0.00822444 |
| Rate error relative to final value | +14.9 ppm | +13.2 ppm |
| Angle error relative to final value | +106 ppm | +53 ppm |
| Time for 100 model seconds at this clock | 0.5 s | 0.2 s |

The 256-cycle tests are constant unit input transients covering 0.128 model seconds. The last row is the hardware time implied by the clock. The direct simulations did not run the full 100-second maneuver. Multiplying the measured core power by that time gives 177 and 71 µJ respectively, assuming similar power over the maneuver.

**Common mode.** DC differential gain near balance is about 73.7 dB at TT, 73.4 dB at SS and 73.9 dB at FF. In the zero-input core test a 10 µA, 15 ns pulse into each output displaced common mode by about 65 mV with feedback enabled and 137 mV with the sensor input fixed. Recovery to within 1 mV took about 40 ns and 1.54 µs respectively. This comparison uses the core without the output sampler. A separate phase-margin analysis would still be needed.

**Offset.** At 400 kHz, dividing the zero-input increment change caused by a 1 mV differential input offset by a nominal full-drive packet gives −3,372 ppm without autozero and about +40 ppm with compensation and CDS. In the 14-cycle cascade the same offset produced a final normalized rate pedestal around −0.00278 before output subtraction. After subtraction and gain trim the residual was about 0.00000028. The short and long tests serve different purposes. CDS suppresses correlated errors but still samples thermal noise.

**Retention.** With no cancellation, repeated isolation increased a 0.2-unit rate state by about 16 ppm per clock. The compensated rate stage measured +0.024 ppm per clock at 0.2 units and −0.331 ppm at 1 unit in the last 50 of 192 clocks at 400 kHz. The corresponding angle-stage result at 1 unit was +0.0029 ppm. These values are small enough that temperature, load, layout parasitics, timestep choice and the settling of the averaging network matter. The hold experiment sets an initial charge with a temporary series voltage step, then applies zero differential drive. The first cycles are excluded from the late fit.

**Corner limits.** This is a deterministic TT design with selected SS, FF, temperature, loading and mismatch perturbations. At SS and 1 MHz the trimmed 14-step rate reaches 0.007687 versus 0.007 ideal, about 9.8% high. At TT it reaches 0.00700001. The fixed bias and timing are not ready across process corners. There is no statistical yield claim. The thermal scenarios below are separate from the SPICE corner tests.

## Comparison with the preceding designs

[Model](projection.py) · [All runs](projection.csv) · [Pooled errors](summary.csv) · [Generation 2 results](../gen2/summary.csv) · [Continuous design](../../ti/README.md)

**RMS thruster opening error in model µs.** Divide by speed for physical time.

| Configuration | 200× | 500× |
|---|---:|---:|
| Tuned continuous OPA189, earlier full-duration TI simulation | 22.2 | — |
| Generation 1 ideal reconstructed ramp | 11.7 | 11.7 |
| Generation 2 differential switchgear, fitted readout | 54.9 | 70.3 |
| SKY130 without CDS, unity gain assumed | 1,837 | 1,590 |
| SKY130 with CDS and no output gain correction | 21,991 | 21,879 |
| SKY130 with CDS and fixed gain trim | **380** | **474** |
| SKY130 with exact gain calibration | 367 | 465 |
| SKY130 calibrated core with the Gen 2 readout fit | 316 | 562 |
| SKY130 calibrated core plus assumed packet and read noise | 2,438 | 2,449 |

These are evidence levels of different fidelity. The SC entries use a continuous-time pilot and event-driven valve model with a discrete analog plant. They pool eight relative command phases and match 230 reference openings with a two-second guard. Both fixed-trim runs had 230 openings within 100 s and no unmatched events. The fixed-trim predictions have RMS attitude errors of 0.000755° and 0.000860°. The earlier continuous result uses its own matched reference and a single nominal alignment.

The simulator fits the fractional change of each stored state to a + b x² + c x⁴ at x = 0.2, 0.6 and 1 using the final 50 cycles. It adds x times this quantity at each transfer. This assumes symmetry between arms. It is an interpolation model for signal-dependent memory, not a microscopic error law. For fixed trim both stage gains use the bipolar rate measurement. The short angle trace has too little signal to extract an independent ppm slope reliably. The nominal comparison uses ideal ramp reconstruction after sampling. The alternate row reuses the Gen 2 read window, extrapolation and feedthrough fit with ideal level conversion.

**Sensitivity to the fit is consequential.** Using early samples instead of the final 50 clocks changes the calibrated projections from 367 to 891 µs at 200× and from 465 to 83 µs at 500×. Neither window establishes the asymptotic error of a 200,000-cycle physical implementation. Correcting the fitted linear and cubic state terms mathematically gives 32.5 and 14.7 µs. That is a diagnostic scenario, not a circuit result. The end-to-end accuracy ranking should be tested again with a longer retention calibration and independent validation states.

### Thermal scenario

Thirty-two draws per speed cycle through eight phases. The assumed packet standard deviation per normalized update is √(kT Cs)/(0.18 Cf), combining acquisition and transfer with differential averaging. Independent read noise has standard deviation √(kT/(2 Ccds))/0.18. These give about 0.96 µunit per packet and 255 µunits per read at 300 K. Read noise alone raises the projected opening RMS to 2.28 and 2.32 ms. This is an assumed sampling model. There was no transient BSIM noise simulation, and reset correlations, aliasing, amplifier noise, supply noise and common-mode rejection can change it. An independently noisy sample can move the hard dead-band crossing even if its mean is zero.

**Design decision.** Keep the 400 kHz integrated core as an experiment. First measure charge retention versus state after common-mode settling, trim charge return and reduce the noise at the receiving sampler. Increasing the CDS capacitor, changing the sensing buffer and testing a larger differential swing are reasonable experiments. They trade area, settling current and headroom. The 1 MHz SS startup error needs resolution before choosing the faster setting.

## Local reproduction

All runs used local Ubuntu 24.04 under WSL. The build used the clean C:/dev/ngspice fork at b077f4ff69a71b772476c69969a4d4ff89f92290, reporting ngspice 47+. The PDK was the local SKY130A Ciel version a492ff787163f93ce9ebc382b23c58c0de33afa3. The default matrix solver was KLU. Tighter and full-MIM checks request sparse. The main tolerance is 2×10⁻⁵, tightened to 8×10⁻⁶ with a maximum transient step of T/300 instead of T/100. More aggressive settings and some explicit bank variants encountered timestep failures. No failed trace is used as a result.

The [local script](local.sh) uses an existing NGSPICE executable or builds the pinned local commit in a private temporary directory and installs under the user's cache. It expects the local toolchain, NumPy, SciPy, Matplotlib and C++17. Set SKY130A to the root of the PDK if it is not at ~/.ciel/sky130A. No network or cluster is used.

```bash
cd /mnt/c/dev/llrv-attitude-control/analog/loop/sc/sky130
bash local.sh check
bash local.sh deck 200
bash local.sh deck 500
bash local.sh bench
bash local.sh mim
bash local.sh project
```

The deck commands stage the relative PDK link and ngspice initialization in a new local temporary directory. They print the trace location. The batch runs cache compressed waveforms in ignored runs/. The project command also needs the adjacent Gen 2 CSVs for the readout comparison. The same projection and plotting scripts can run on Windows. Choose a fresh cache if the device model files or simulator binary change at the same paths.
